# From nine IoT assignments to a classroom controller

**Group 11 · IT4735E · Architecture notes for the defense**

Consider one question. A manager schedules a class for 09:00. The device
receives a fan window starting at 08:50, then Wi-Fi drops at 08:48.
Who starts the fan, and what should the lecturer see?

The **backend** planned the window and checked whether the device received
it. The **ESP32** evaluates the saved window against its own clock and drives
the relay in automatic mode. The **dashboard** marks the readings stale once
fresh telemetry stops. When connectivity returns, the backend must distinguish
a delayed measurement from the room's current state.

This example is illustrative. The [test and evidence guide](#5-how-to-demonstrate-the-design)
identifies what can be verified without a physical board.

## 1. How the assignments connect

The paths below refer to the local course folder
`/home/bon/20261/IT4735-IoT-va-Ung-dung/`. Labs 8 and 9 are under
`last_assignments/CaNhan_202416803/`. The group and individual solutions
sometimes cover different features. These comparisons identify shared design
patterns without claiming direct code reuse or a particular development order.

### Labs 1 and 2. Which side initiates communication?

In Lab 1, `bai1_lab/server.py` implements `GET /api/sensors` with Python's
`BaseHTTPRequestHandler`. A client asks for a JSON snapshot. The individual
`bai1_http_api/` solution also sends measurements to ThingSpeak and reads
them back. In Lab 2, `bai2_mqtt/lab_nhom11/subscriber.py` subscribes to a
telemetry topic at QoS 1 and handles malformed JSON. A publisher can send a
measurement without waiting for a browser request.

**Project decision.** Use both patterns. The ESP32 publishes autonomously.
The [HTTP handler](../backend/server.py#L119) serves a room snapshot from SQLite
when an authorized user requests it. Opening another dashboard does not
trigger another physical sensor read. Closing every browser leaves telemetry
collection and scheduling running.

### Labs 3 and 5. What counts as success?

In `bai3_amqp/consumer.py`, the RabbitMQ consumer acknowledges a delivery
even after logging a JSON error. That ACK tells the queue how to handle the
delivery. It cannot establish that the measurement was valid. In Lab 5,
the group compared GET, form POST and JSON POST in
`bai5_http/lab_nhom11/sketch.ino`. The individual `sendThingSpeak()` in
`bai5_http/sketch.ino` checks the returned entry ID as well as HTTP status.

**Project decision.** Give each layer a precise definition of success.
[Command storage](../backend/commands.py#L11) records a pending request.
[Device firmware](../firmware/sensor_console/telemetry.h#L272) reports its
decision. A new telemetry sample gives a separate observation of relay state.
The project uses Mosquitto. The durable RabbitMQ queue from Lab 3 is a useful
comparison when discussing what the ESP32's RAM buffer loses on power failure.

### Labs 4 and 7. How does control continue while communication waits?

In `bai4_wokwi/sketch.ino`, `checkMotion()` runs on each loop pass while
`millis()` gates DHT22 reads. In `bai7_freertos/sketch.ino`, `TaskSensor()`
queues readings and `TaskSend()` holds a pending reading across HTTP retries.
The lab makes the cost of waiting for a network response visible.

**Project decision.** The [ESP32 loop](../firmware/sensor_console/sensor_console.ino#L118)
checks control and radar between periodic sensor reads. The [MQTT callback](../firmware/sensor_console/telemetry.h#L90)
passes commands and publish acknowledgements through two FreeRTOS queues.
A separate RAM ring buffer holds telemetry. This distinction matters when
explaining the implementation. The capstone does not reproduce Lab 7's three
pinned tasks. If Wi-Fi fails, the controller can still evaluate thresholds.
A power cycle clears the buffer, and a saved schedule needs a valid clock
before it can run.

The [radar and ventilation guide](Occupancy_and_Ventilation.md) follows the
GPIO32 signal to the GPIO23 LED, the dashboard and the temperature controller. The firmware
can show a dropout locally even if no telemetry sample captures it. The
120-second vacancy timer keeps the thermal profile stable during that
dropout while preserving the short hold for measurement.

### Lab 6. How does an LED command become a fan command?

`bai6_mqtt/sketch.ino` validates all requested LED values before writing
any GPIO, then publishes retained LED state. A physical fan adds a conflict
the LED exercise did not have. A manual command can disagree with the local
automatic controller.

**Project decision.** The [command handler](../firmware/sensor_console/telemetry.h#L241)
requires manual mode for direct fan changes. Switching to manual initially
preserves the current fan state. In automatic mode the [relay logic](../firmware/sensor_console/control.h#L137)
combines threshold demand with the schedule.

```cpp
fan = manualMode ? manualFan : thermalDemand || co2Demand || scheduled;
```

At 09:00 the scheduled request ends. If CO₂ is still high, the threshold
request can keep the fan running. The project rejects retained commands
because replaying an old request after reconnection could change a physical
output unexpectedly.

### Lab 8. What does “latest” mean?

The group Web API in `last_assignments/Nhom11_IoTApi_Source.zip` implements
CRUD with ASP.NET Core, EF Core and SQLite. The individual
`Bai8/IoTApi/Controllers/SensorDataController.cs` adds time filtering, a result
limit and a latest-per-sensor query. Each sensor can therefore contribute a
value from a different timestamp.

**Project decision.** [Room state](../backend/storage.py#L33) returns a single
live device snapshot. [History](../backend/storage.py#L97) orders measurements
by observation time and samples across the requested interval. Both projects
use IDs to break timestamp ties. The capstone uses Python and SQLite and
also distinguishes delayed measurements from fresh ones.

### Lab 9. Which platform services do we need?

`Bai9/device.py` provisions a simulated ThingsBoard device, publishes readings
and uses the request ID in the MQTT topic to correlate an LED RPC reply.
`Bai9/Bao_cao_Bai_9.md` demonstrates alarm hysteresis. After the simulated
temperature rises above 35 °C, the alarm remains active at 34.5 °C until the
temperature falls below 34 °C.

**Project decision.** The ESP32 applies hysteresis to the fan using temperature
and CO₂. The two requests latch independently. The radar selects the
temperature profile after a vacancy delay. The alarm LED has separate logic.
Our command ID travels in the payload and links the device response to a
stored request. The [platform comparison](#4-should-we-adopt-thingsboard)
explains which other functions our team operates.

## 2. What the IoT backend owns

Mosquitto routes MQTT messages. The receiver interprets them. The rest of
the backend maintains room state, decides who can act, plans future control
and records whether a command succeeded.

```mermaid
flowchart LR
  E[ESP32] <-->|MQTT over WSS| N[Nginx]
  B[Dashboard] <-->|HTTPS JSON| N
  N <-->|WebSocket /mqtt| M[Mosquitto]
  N <-->|HTTP loopback| A[Python API]
  M -->|Telemetry and ACKs| R[Receiver]
  R -->|Validated records| D[(Room SQLite)]
  A <-->|State and timetable| D
  A <-->|Session and scope| U[(Accounts SQLite)]
  D -->|History and latest state| P[Planner and scheduler]
  P -->|Fan windows| C[Command handling]
  A -->|Authorized request| C
  C -->|Pending ID| D
  C -->|MQTT command| M
```

The boxes show responsibilities. [server.py](../backend/server.py#L263)
starts the receiver and scheduler as background threads in the same process
as the HTTP API. Restarting that service interrupts all three. Mosquitto has
its [own service](../deploy/ubuntu/iot-g11-mqtt.service) and communicates
with the backend over authenticated loopback TCP.

| Design question | Implementation and consequence |
|---|---|
| Who sent the message? | [Provisioning](../deploy/ubuntu/provision.py) assigns broker access. The [receiver](../backend/receiver.py#L79) checks room, device and source against configuration, keeping simulator and hardware data distinct. |
| Is the payload usable? | [Validation](../backend/receiver.py#L19) checks types, ranges and device fields. A valid JSON document can still contain impossible sensor values. |
| How much data can we keep? | At one sample every five seconds, one uninterrupted stream produces 17,280 samples per day. [Storage](../backend/storage.py#L69) prunes raw measurements on writes and caps history responses at 600 points. Seven days of samples and a seven-day live trial are different evidence. |
| Who may act? | [Access checks](../backend/access.py#L40) scope managers by building and lecturers by room. [The API](../backend/server.py#L237) restricts lecturer commands to mode and fan. The server enforces permissions even if a UI button is hidden. |
| What should happen before a class? | [Planning](../backend/planning.py#L47) uses timetable entries with 5, 10 or 15 minutes of lead time based on occupied temperature limits and shared CO₂ limits. |
| How does a changed plan reach the node? | [The scheduler](../backend/scheduler.py#L24) compares expected windows, prior ACKs and the reported revision. The [device](../firmware/sensor_console/control.h#L149) saves new windows in NVS. A change made during an outage must wait for reconnection. |
| Who keeps the service running? | The team maintains [Nginx routing](../deploy/ubuntu/nginx-https.conf), [systemd services](../deploy/ubuntu/), broker credentials and [certificate renewal](../deploy/ubuntu/renew-cert.sh). The deployment has one backend and no automatic failover. |

## 3. Two failures that shape the code

### A delayed sample arrives after a live sample

Suppose the device captured B at 08:48:10 while disconnected. After
reconnecting it delivers fresh D at 08:51:00 and replays B one second later.
An interface that simply displayed the last insert would jump back in time.

The [receiver](../backend/receiver.py#L56) reconstructs the observation time
of B from its age and, when available, its capture timestamp. The following
query from [storage.py](../backend/storage.py#L33) selects the live snapshot.

```sql
SELECT received,payload FROM readings WHERE json_extract(payload, '$.source')=?
AND json_extract(payload, '$.device_id')=? AND observed IS NULL
ORDER BY received DESC, id DESC LIMIT 1
```

Here `observed IS NULL` identifies the live path. B appears at its capture
time in history, while D remains the latest live reading. If the device sends
B twice, a unique index on source and sample ID suppresses the duplicate.
The planner no longer uses historical presence to add class windows.

### A lecturer sees a command timeout

| Signal | What the operator can conclude |
|---|---|
| HTTP 202 with command ID | The API accepted the request and reports it as pending. |
| MQTT PUBACK for the command publish | The broker acknowledged the publisher's message. |
| Application ACK with matching ID | The device reports `applied` or `rejected`. A wrong target or invalid ID can be ignored before an ACK is generated. |
| Fresh telemetry with the requested state | A subsequent sample reports the expected fan output. |
| Independent airflow measurement | This would help establish a ventilation effect. The current node has no airflow feedback sensor. |

The [five-second timeout](../backend/commands.py#L33) means confirmation was
missing at the deadline. A matching ACK may still [update the record](../backend/storage.py#L83).
Check the latest command result and fresh telemetry before issuing another
command. The firmware separately [checks expiry](../firmware/sensor_console/telemetry.h#L241)
to reject stale commands. A late ACK and a late command have different effects.

## 4. Should we adopt ThingsBoard?

**Keep the existing stack for this submission.** Lab 9
provides a concrete alternative for discussing the cost of owning a platform.
The comparison below uses the functions exercised in that lab. It does not
claim a migration was tested.

| Capability | Lab 9 implementation | Group 11 implementation |
|---|---|---|
| Device onboarding | MQTT provisioning and saved device token | Deployment script, per-device credentials and topic ACLs |
| Telemetry | Simulated Python device publishes to ThingsBoard | ESP32 publishes through Mosquitto to a validating receiver and per-room SQLite |
| Remote action | Dashboard LED RPC and request-specific response | Room-scoped API, command ID, expiry, ACK and telemetry check |
| Alarm or control rule | Platform temperature alarm with separate activation and clearing thresholds | Local fan hysteresis, schedule and alarm output on the ESP32 |
| Operator interface | ThingsBoard dashboard | Custom classroom views for assigned rooms, timetable, controls and recent commands |

A platform could reduce the work of building common device-management and
dashboard functions. Adopting it now would require mapping room permissions,
command outcomes, buffered observations and schedule revisions into the new
system, then repeating integration and timing tests. The planner and firmware
would still need classroom-specific behavior. Local control is compatible
with either architecture.

Keeping the current design leaves the team responsible for updates, backups,
certificate renewal, monitoring and recovery. Revisit the decision if adding
buildings makes onboarding and fleet administration a recurring burden. A
useful pilot would migrate one simulated room and test room isolation, replay
ordering and schedule recovery before moving physical devices.

Lab 9 compared HTTP with and without connection reuse against MQTT on
loopback. Its result informs protocol selection, but the network, TLS path
and device differ from our VPS setup. Use the [project measurements](IoT_Group11_Report.md#53-hardware-benchmark-results)
for claims about this system.

## 5. How to demonstrate the design

From the repository root, run the focused receiver test without a board.

```sh
python3 -m unittest discover -s tests -p test_receiver.py -k replay -v
```

Open the [assertions](../tests/test_receiver.py#L80) and trace three events.
A replay enters history without creating live state. A fresh sample establishes
live state. The repeated replay is ignored.

For the class and command paths, run `python3 run.py` and follow the
[simulator walkthrough](IoT_Group11_Report.md#g2-demo-script). The
[room isolation test](../tests/test_project.py#L208) checks server permissions.
The [schedule test](../tests/test_project.py#L244) exercises edits and device
synchronization. Verify actual relay operation during a Wi-Fi outage on a
powered board with a valid clock and a previously synchronized window.
Record fan state separately from any claim about outdoor air exchange.

**Closing point for the defense.** The receiver answers “What arrived?”
The backend also answers “Which state is current, who can change it, and
what should the device do next?” The ESP32 decides whether to energize the
relay with the information it already has.
