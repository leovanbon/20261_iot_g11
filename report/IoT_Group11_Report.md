# Classroom environment monitoring and proactive ventilation

**IT4735E · IoT and Applications · School of Information and Communication Technology, Hanoi University of Science and Technology**

**Group 11 · Final project report · 20 December 2026**

| Item | Value |
|---|---|
| Course | IT4735E, IoT and Applications (SoICT, HUST) |
| Project | Classroom monitoring and proactive ventilation, per-room deployment |
| Devices | ESP32, DHT22, CO₂ sensor (MH-Z19/C8), LD2420 mmWave presence radar, fan relay, alarm LED |
| Server | Ubuntu VPS: Nginx TLS, Mosquitto, Python backend, SQLite |
| Repository | Group 11 source tree (this repository) |
| Demo | `python3 run.py` at `http://127.0.0.1:8080`, rooms `room01`, `room02` |

## Team

The repository git history contains a single author, so the team roster below is a
placeholder that the group must fill in before submission. Contribution
percentages, student IDs and peer-assessment results are likewise pending.

| Member | Student ID | Role (architecture layer) | Main deliverables owned | Peer-assessment average |
|---|---|---|---|---|
| TO FILL | TO FILL | Device lead: hardware, wiring, firmware | BOM, pin table, firmware sources | TO FILL |
| TO FILL | TO FILL | Backend lead: server, database, API | Schema, endpoint list, tests | TO FILL |
| TO FILL | TO FILL | Interface lead: dashboard, UX | Screens, demo script | TO FILL |
| TO FILL | TO FILL | Deployment and security lead | VPS install, security dossier | TO FILL |

## Abstract

Classrooms often hold more people than their ventilation was designed for. The
air gets stuffy, CO₂ rises above 1,000 ppm, and the only control available is a
manual switch that nobody moves until discomfort is already obvious. Group 11
built a system that measures temperature, humidity, CO₂ and presence in a
classroom, keeps the fan under local control that survives network loss, and
pre-ventilates the room before a scheduled class arrives. The device is an
ESP32 with three sensors and a relay. It sends telemetry over MQTT every 5 s,
executes hysteresis thresholds and a stored schedule in firmware, and buffers
up to 1,024 samples in RAM during outages. A Python backend stores each room in
its own SQLite database with 7-day retention, predicts occupancy from the
timetable plus 28 days of history, computes fan windows, and syncs a revised
schedule to the device over MQTT with revision numbers. A dashboard gives the
building manager and lecturers live status, history charts, thresholds,
timetable editing and account management. The system ran against a real VPS
over HTTPS/WSS. Final hardware benchmarks: 20/20 new samples displayed within
10 s (median 2.232 s, max 2.262 s capture to screen), 10/10 fan commands
acknowledged (median 1.448 s), and offline detection at 14.973 s from the last
received sample against a 15 s target. A 60.35 h field profile recorded 35,107
samples with 98.14 percent of samples carrying all three measurements valid.
Simulated seven-day storage handled 120,960 records with median history queries
of 294.68 ms. The report also documents what is not done: a signed OTA path,
mutual TLS, a seven-day continuous live trial, audit logging of admin actions,
and a legal basis statement for occupancy data remain open, and we explain why
they matter.

## Table of contents

1. [Introduction](#1-introduction)
2. [Requirements analysis](#2-requirements-analysis)
3. [System design](#3-system-design)
4. [Implementation](#4-implementation)
5. [Testing and results](#5-testing-and-results)
6. [Evaluation](#6-evaluation)
7. [Conclusion and future work](#7-conclusion-and-future-work)
8. [Teamwork and project management](#8-teamwork-and-project-management)
9. [References](#9-references)
- [Appendix A: Requirements tables](#appendix-a-requirements-tables)
- [Appendix B: Bill of materials](#appendix-b-bill-of-materials)
- [Appendix C: Architecture diagram](#appendix-c-architecture-diagram)
- [Appendix D: Wiring diagram and pin table](#appendix-d-wiring-diagram-and-pin-table)
- [Appendix E: Database schema](#appendix-e-database-schema)
- [Appendix F: API endpoint list](#appendix-f-api-endpoint-list)
- [Appendix G: Interface screenshots and demo script](#appendix-g-interface-screenshots-and-demo-script)
- [Appendix H: Fault log and lessons learned](#appendix-h-fault-log-and-lessons-learned)
- [Appendix I: Trial operation log](#appendix-i-trial-operation-log)
- [Appendix J: Security dossier](#appendix-j-security-dossier)
- [Appendix K: Handover dossier](#appendix-k-handover-dossier)
- [Appendix L: Teamwork and peer assessment](#appendix-l-teamwork-and-peer-assessment)

## Abbreviations

| Term | Meaning |
|---|---|
| ACL | Access control list (Mosquitto topic permission file) |
| ACH | Air changes per hour |
| ACK | Acknowledgement message from device to server |
| BOM | Bill of materials |
| CO₂ | Carbon dioxide concentration in ppm |
| CSV / JSON | Common data exchange formats used by the evaluation scripts |
| GPIO | General purpose input/output pin |
| HTTPS / WSS | HTTP over TLS, WebSocket over TLS |
| MQTT | Lightweight publish/subscribe protocol, version 3.1.1 |
| NVS | Non-volatile storage on ESP32 (Preferences) |
| OTA | Over-the-air firmware update |
| QoS | MQTT quality of service level (1 = at least once) |
| RH | Relative humidity in percent |
| RP | Reading period, 5 s sample cycle in this project |
| SNTP | Simple network time protocol |
| TCO | Total cost of ownership |
| UART | Serial interface used by the CO₂ sensor |
| VPS | Virtual private server |
| WAL | SQLite write-ahead logging |

# 1. Introduction

## 1.1 The problem

The group started from a specific classroom, not from a component list. A room
that seats up to 50 people can push the CO₂ concentration above 1,000 ppm
within a class session if ventilation stays off. Above that level occupants
report stuffiness, drowsiness and reduced concentration, and many Vietnamese
classrooms have no fixed ventilation schedule at all. The person who opens a
door or turns on a fan is usually the lecturer, and they do it after the room
already feels bad, which means the room spends the first ten minutes of class
in a state the occupants can feel but the facility team never sees.

Three gaps make the problem measurable rather than anecdotal.

1. Nobody knows what the room actually looked like. There is no record of
   temperature, humidity, CO₂ or occupancy over the day, so decisions about
   ventilation are based on how people feel at the moment, not on data.
2. The fan is only manual. A threshold that triggers automatically, such as
   turning the fan on above 1,000 ppm and off again below 800 ppm, does not
   exist, and a threshold without hysteresis would chatter.
3. Prevention is impossible. Waiting for the CO₂ threshold means accepting a
   bad first ten minutes. The room needs ventilation *before* people arrive,
   which requires knowing when people will arrive.

## 1.2 User groups

| User | What they need | What the system gives them |
|---|---|---|
| Building manager | One view of many rooms, control over thresholds and schedules, account administration | Overview of all rooms with online status, threshold editing per room, timetable and fan window editing, lecturer account creation |
| Lecturer | Know whether their assigned room is currently healthy, override the fan when needed | Room view limited to their assignments, mode switch and manual fan, recent command status |
| Facility team (indirect) | Evidence of room conditions after the fact | Seven-day history per room with 600-point charts and retention deletion |
| Occupants (indirect) | Air that is already fresh when they sit down | Proactive ventilation driven by the timetable and occupancy history |

The distinction between direct and indirect users matters for the security
design. Lecturers get only their assigned rooms. The building manager sees
every room in their buildings. Occupants never see the dashboard and are not
identified by the system.

## 1.3 Objectives

The project set measurable objectives so that later chapters can compare
intention against evidence.

| Objective | Target |
|---|---|
| Measure temperature, humidity, CO₂ and presence per room | Every 5 s, errors reported as `co2_status` values rather than silently dropped |
| Local control survives network loss | Hysteresis thresholds and stored schedule execute on the device without the server |
| Remote control is safe | Command carries an ID, target device and 5 s expiry; device ACKs applied or rejected |
| History is retained but bounded | 7 days per room, maximum 600 chart points per query, deduplicated by `sample_id` |
| Predict the next 24 h occupancy | Timetable plus historical 30-min slots with at least 12 samples per slot, at least 2 days of data, ratio at or above 65 percent |
| Pre-ventilate before class | Fan starts 5, 10 or 15 minutes before occupancy depending on current conditions |
| Display latency | New sample visible on the dashboard within 10 s |
| Command acknowledgement latency | Fan command ACK within 5 s |
| Offline detection | Flag the room offline within 15 s of the last received sample |
| Public deployment | HTTPS dashboard, WSS device transport, authenticated broker, per-device credentials |

## 1.4 Scope and constraints

In scope: one hardware room (`room01`, Phòng 101) with a real ESP32 and one or
more simulated rooms sharing the same backend, the same REST API and the same
dashboard. Out of scope: room air conditioning, fire safety, certificates of
calibration for the sensors, mobile applications, and multi-building scale
beyond a single manager scope.

Constraints the team accepted up front:

- The device is mains powered. Battery operation would change the sensor duty
  cycle and the whole communication budget (Chapter 2.5 in the course).
- The CO₂ sensor is a consumer module without a calibration certificate. The
  system treats its absolute value as approximate and its trends as useful.
- The VPS is a single Ubuntu instance. High availability is explicitly out of
  scope, and the report treats the single backend as a known limitation.
- The physical room is shared, so radar ground truth labels are not available.
  Presence accuracy is evaluated on a synthetic model, not on the real room.

## 1.5 Expected benefit

The course asks for a quantified benefit, so the team fixed a simple model and
then tested it. Occupants emit about 0.0045 L/s per person of CO₂. A 180 m³
room with the fan off exchanges about 0.5 ACH. In that model, 35 people
occupying the room continuously would push the steady state toward roughly
6,700 ppm, and the simulated 2 h trace with a threshold-only policy peaked at
2,827 ppm (recirculation scenario, seed 473501, class size 35) because
occupancy is intermittent and the fan turns on above 1,000 ppm. The field
profile recorded a P95 of 1,566 ppm over 60.35 h, lower than the model peak
because the real room's occupancy was not a full class for the whole window
(`evaluation/results/do-that-vps.json`). Pre-ventilation cannot fix every
case, but it can lower the entry concentration when the modelled initial level
is high. The simulated trials in Chapter 5 show median entry CO₂ reductions of
53.6 ppm in the low-exchange scenario and 200.6 ppm in the high-exchange
scenario, with fan runtime increasing by 6.8 to 15.0 minutes per 2 h session.
The report treats these as a model result, not a field measurement.

## 1.6 Link to course concepts

Chapter 1 defines an IoT system as an object plus connectivity plus data, and
describes the collect, transfer, analyze, act loop. This project maps onto it
directly: sensors collect, MQTT transfers, SQLite and prediction analyze, and
the fan relay acts. Two Chapter 1 ideas shaped the design more than any other:

- The architecture must justify itself before the parts are chosen. The team
  settled the four-layer design and the protocol per hop first, and only then
  picked an ESP32 and a consumer CO₂ module.
- Economics: the project tracks a CapEx/OpEx split and a five-year TCO in
  Chapter 6, because a self-hosted VPS moves cost from an obvious subscription
  to a less obvious operations burden, and Chapter 1 warns that OpEx is
  systematically underestimated.

# 2. Requirements analysis

## 2.1 Method

Requirements were written as verifiable statements with a test method, not as
a feature wish list. Each functional requirement (FR) names an observable
behaviour and each non-functional requirement (NFR) names a number with a unit
and a verification method. The tables below summarise the requirements. The
full tables with verification methods appear in Appendix A.

## 2.2 Functional requirements

| ID | Requirement | Priority |
|---|---|---|
| FR1 | Measure temperature, humidity, CO₂ and presence every 5 s | Must |
| FR2 | Report CO₂ sensor state as `ok`, `warmup`, `uart_error` or `out_of_range` | Must |
| FR3 | Keep the fan under local hysteresis control when the network is down | Must |
| FR4 | Switch between automatic and manual fan mode, and manual on/off | Must |
| FR5 | Store thresholds and the fan schedule on the device in NVS | Must |
| FR6 | Buffer up to 1,024 samples in RAM during outages and replay them after reconnect | Must |
| FR7 | Publish telemetry over MQTT QoS 1 with a unique `sample_id` per sample | Must |
| FR8 | Apply a remote command only when it matches the device ID and is not expired | Must |
| FR9 | Send an ACK (`applied` or `rejected`) for every command | Must |
| FR10 | Sync fan windows from the backend with a monotonic revision number, max 32 windows | Must |
| FR11 | Predict occupancy for the next 24 h from the timetable and history | Must |
| FR12 | Provide a dashboard with live status, history, control, thresholds, timetable and accounts | Must |
| FR13 | Limit manager actions to their buildings and lecturers to their assigned rooms | Must |
| FR14 | Keep 7 days of history and delete older records | Must |

## 2.3 Non-functional requirements

| ID | Requirement | Target | Verified by |
|---|---|---|---|
| NFR1 | Display latency: new sample visible on the dashboard within 10 s | 10 s, 20 of 20 trials | `evaluation/results/benchmark-cuoi-ky.csv` (NFR1 rows) |
| NFR2 | Command ACK within 5 s and device telemetry matches the requested state | 5 s, 10 of 10 trials | `evaluation/results/benchmark-cuoi-ky.csv` (NFR2 rows) |
| NFR3 | Offline detection within 15 s of the last received sample | 15 s, tolerance from the 1 s polling loop | `evaluation/results/do-tre-offline-thiet-bi-that.json` |
| NFR4 | Retention and query bounds | 7 days kept, max 600 points per query | `tests/test_receiver.py`, `evaluation/results/ket-qua-chay.json` |
| NFR5 | Authorisation isolation | Lecturer cannot read or write another room | `tests/test_permissions_and_room_isolation` |

The targets trace back to the course acceptance-criterion rule: an alert must
reach the operator within a stated time, not "quickly". The team fixed 10 s,
5 s and 15 s before writing firmware so the numbers could be tested on
hardware rather than argued about.

## 2.4 Use cases

| Use case | Actor | Flow | Failure handling |
|---|---|---|---|
| UC1 Monitor a room | Lecturer or manager | Sign in, choose room, see live values, connection status, alarm | Offline label appears if no sample in 15 s |
| UC2 Override the fan | Lecturer | Switch to manual, click fan on/off, see command status pending then applied or rejected | Rejected commands show the reason (for example "Switch to manual mode first") |
| UC3 Change thresholds | Manager | Open the threshold card, edit values, save; command synced to device | Invalid values rejected with 400 |
| UC4 Schedule a class and its ventilation | Manager | Add or edit a timetable entry, see predicted windows and lead time | Overrides can cancel, customise or restore one occurrence |
| UC5 Manage lecturer accounts | Manager | Create, edit, disable lecturers, assign rooms | Password change or room change revokes open sessions |
| UC6 Recover from an outage | System | Device buffers, replays after reconnect, receiver stores replayed samples at capture time | Replay never replaces live state |

## 2.5 Constraints and assumptions

- The device has mains power and 2.4 GHz Wi-Fi with internet access.
- The VPS has a public IPv4 address and a DNS name under the group's domain.
- Room sensor positions are not fixed for the whole trial period, which is a
  stated limitation of the presence data.
- One physical room only; additional rooms are simulated.

# 3. System design

## 3.1 Four-layer architecture

The architecture follows the four-layer model from the course, and each hop
names its transport and application protocol. The same diagram appears in
Appendix C with annotations about what was built versus reused.

```mermaid
flowchart LR
    subgraph L1["1. Device layer"]
        S["DHT22 · CO₂ UART · LD2420"] --> E["ESP32 · thresholds · NVS · RAM buffer"]
        E --> A["Fan relay · alarm LED"]
    end
    subgraph L2["2. Network layer"]
        W["Wi-Fi 2.4 GHz · LAN · Internet"]
    end
    subgraph L3["3. Server layer, Ubuntu VPS"]
        N["Nginx · TLS 443"]
        M["Mosquitto · MQTT"]
        P["Python backend · REST · receiver · scheduler"]
        D[("SQLite per room · accounts")]
        N <-->|"WSS → 127.0.0.1:18885"| M
        N <-->|"HTTP → 127.0.0.1:18081"| P
        M <-->|"MQTT → 127.0.0.1:18884"| P
        P <-->|"SQL"| D
    end
    subgraph L4["4. Application layer"]
        B["Dashboard web · manager · lecturer"]
    end
    E <-->|"MQTT over WSS /mqtt"| N
    E <-->|"Wi-Fi"| W
    W <--> N
    B <-->|"HTTPS · REST/JSON"| N
```

Hop table:

| Hop | Transport | Application protocol | Why |
|---|---|---|---|
| Device → server | Wi-Fi → Internet → TLS on 443 | MQTT 3.1.1 over WebSocket (WSS) | Standard client/door, single public port, works through the same Nginx entry point |
| Server internal | Loopback TCP | MQTT | Backend and broker stay on the same host, no public exposure |
| Dashboard → server | TLS on 443 | HTTPS REST/JSON | Browser-friendly, stateless request/response, simple caching headers |
| Device internal | GPIO and UART | Proprietary sensor frames | DHT22 one-wire, CO₂ UART 9600 8N1, radar digital output |
| Server internal storage | File I/O | SQL (SQLite) | Single-process backend, per-room files |

## 3.2 Hardware selection

Selection criteria were connectivity, GPIO/UART availability, power and cost
(Chapter 2.1). The team chose an ESP32 dev module for the four reasons the
course lists: Wi-Fi built in, enough pins for three sensors plus two outputs,
5 V/3.3 V power from the classroom, and a low unit price. The alternatives were
a Raspberry Pi Zero (more capable, but heavier power budget and slower boot
after outage) and an ESP8266 (cheaper, but fewer pins and no hardware
security features the team wanted for future TLS work).

| Sensor | Decisive spec | Why chosen | Alternative rejected |
|---|---|---|---|
| DHT22 | Range -40 to 80 °C, 0 to 100 percent RH, one-wire | Common, cheap, adequate resolution, single-pin wiring | BME280 (more expensive, needs I2C and extra pins) |
| MH-Z19 or C8 CO₂ module | 0 to 5,000 ppm, UART 9600 8N1, warm-up 180 s | Measures the quantity that actually drives the problem, not an approximation | VOC or eCO₂ sensors (indirect, uncalibrated for CO₂) |
| LD2420 mmWave radar | Digital presence output with hold timer | Detects presence without images, privacy friendly | PIR (false triggers) or camera (privacy risk) |
| Relay module | Opto-isolated, 5 V coil, active level configurable | Standard fan control, simple state model | Solid-state relay (more expensive for this load) |
| ESP32 dev module | Wi-Fi 2.4 GHz, 34 GPIO, 3.3 V logic, USB power | Fits all sensors, TLS capable, low cost | See alternatives above |

Full BOM with unit prices and quantities is in Appendix B.

## 3.3 Protocol and platform rationale

The team evaluated the candidates explicitly rather than defaulting to MQTT.

| Option | Verdict | Reason |
|---|---|---|
| MQTT QoS 1 over WSS | Chosen | At-least-once delivery fits telemetry deduplication via `sample_id`; QoS 2 would give exactly-once semantics but costs two extra round trips per message, and a unique-index dedup is cheaper; QoS 0 would lose messages during Wi-Fi hiccups |
| CoAP | Rejected | Device would need a matching server and a UDP path; the group already runs Nginx and TLS; MQTT client libraries on ESP32 are mature |
| AMQP | Rejected | Heavier than needed for 3 topics per room |
| HTTP polling from the device | Rejected | Polling every 5 s wastes connections and makes the device the master of the cycle; MQTT is broker-driven |
| MQTT over plain TCP | Rejected for the public hop | Credentials would cross the internet; WSS reuses the Nginx TLS entry point |
| MQTT over plain TCP on loopback | Chosen for the internal hop | Loopback traffic never leaves the host; TLS would complicate the internal configuration without a threat model |

Two MQTT semantics shaped the data model. QoS 1 is at least once, so the
device assigns every sample a `sample_id` (boot id plus sequence) and the
receiver uses a unique index to reject duplicates. PUBACK only tells the
sender that the broker received the message, so the device also treats the
ESP-IDF `MQTT_EVENT_PUBLISHED` as the broker-level confirmation and keeps a
retry timer for cases where the broker ACK is lost.

## 3.4 Edge versus cloud split

The design puts decision-making at the edge for the same reasons Chapter 3.4
argues: the device must keep acting while the network is down, and a 5 s loop
with three sensors is trivially cheap locally. The cloud keeps history, cross
room views, prediction and scheduling, which need more memory and more state
than the ESP32 can hold. The split is explicit:

| Concern | Where | Why |
|---|---|---|
| Sensor reading, filtering, hysteresis, alarm | Device | Local and immediate, survives network loss |
| Schedule execution | Device | Loaded from NVS, runs without the server |
| Offline buffering | Device RAM, 1,024 samples | About 85 minutes of 5 s samples |
| History, retention, prediction | Server | Needs durable storage and a richer model |
| Timetable editing, accounts | Server | Multi-user concern |

## 3.5 Data design

Storage is one SQLite file per room (`room.sqlite` for `room01`, `room-<id>.sqlite`
for any other room) plus `accounts.sqlite` for sessions and lecturer accounts.
The full schema and the index-to-query mapping are in Appendix E. The two
decisions that dominate the design are these:

- Time is stored as Unix seconds in UTC, and the receiver derives an
  `observed` time from `measured_at` and `sample_age_ms` for replayed samples
  so history stays aligned with when the measurement was actually taken.
- History queries are sampled to at most 600 points, which keeps chart payload
  size bounded and the browser responsive.

## 3.6 API design

The REST surface is small and role-aware. The full endpoint table is in
Appendix F. Design choices worth noting:

- Every query accepts a `room` parameter and the server re-checks access
  rather than trusting the client.
- Commands are queued and then delivered, so the API returns `202` with a
  command ID and the dashboard polls `/api/state` for the status.
- Mutations require a JSON body of at most 4,096 bytes and an `Origin` header
  matching the public origin on the VPS deployment.

## 3.7 Security design

The security design follows the lifecycle view from Chapter 4 and the
twelve-item checklist in Section 4.5.5. Appendix J records the evidence per
item. The headline decisions:

- Per-device MQTT credentials with an ACL that lets a device publish only its
  own telemetry and ACK topics and read only its own command topic.
- A separate backend MQTT account on a separate loopback listener.
- No anonymous listeners on the VPS; the local LAN demo listener is anonymous
  but documented as trusted-LAN only.
- TLS 1.2/1.3 at Nginx with Let's Encrypt certificates and a renewal hook.
- Scrypt password hashes, SQLite-backed sessions with an 8 h lifetime,
  `HttpOnly; SameSite=Strict` cookies (plus `Secure` and `__Host-` on the VPS).
- Login rate limiting at Nginx (10 requests/min per IP) plus a backend limiter
  of 15 failures per 60 s per IP and account.
- An origin check on every mutation.
- Session revocation when an account's rooms, password or enabled flag change.
- Receiver revalidation of topic, device ID and source before storing a
  payload, so a device cannot write another room's data even if MQTT ACLs
  were misconfigured.
- Command expiry of 5 s with a target check and ACK, so a stale command cannot
  fire later.

Known gaps are documented rather than hidden: no signed OTA or rollback, no
mutual TLS on the device hop, no admin-action audit log, and no formal legal
basis statement for occupancy data. See Appendix J.

## 3.8 Deployment design

The VPS deployment is a two-step script: `stage` installs everything with
HTTP-only Nginx and an ACME webroot, and `publish` obtains the certificate,
enables the WSS listener and installs the HTTPS vhost. The design keeps only
ports 80 and 443 public; the broker listeners and the backend bind to
loopback. Full details are in Appendix K. The team justified the two-step
script instead of Docker Compose: the VPS is already managed with `apt`,
systemd and Nginx, the script pins those versions rather than adding an image
layer, and the deployment is reproducible from a fresh Ubuntu instance in two
commands. A Compose file remains future work if the system is handed to an
operator who prefers containers.

# 4. Implementation

## 4.1 Firmware (ESP32)

Source: `firmware/sensor_console/sensor_console.ino` plus `control.h`,
`telemetry.h` and `clock_sync.h`. The sketch is a single loop that never
blocks on network I/O, which keeps the 5 s sampling cycle accurate even when
the MQTT client is reconnecting.

Key implementation points:

- Sampling: `DHT.readTemperature` and `readHumidity` are called every 5 s. The
  CO₂ module is read once per cycle with a 1.5 s timeout; the firmware
  auto-detects the MH-Z19 request/response frame and the C8 broadcast frame by
  header bytes and checksum, and discards queued C8 frames so the sample is
  always current.
- Warm-up: the first 180 s after boot report `co2_status: warmup` with
  `co2: null`, because NDIR modules need to reach thermal stability.
- Presence: the LD2420 output is read on a pin with a 3 s hold in firmware.
  The physical sample used `G11_PRESENCE_PIN 32` rather than the default 33,
  which is documented in Appendix D.
- Control: `control::update()` runs the hysteresis (`temp_on`/`temp_off`,
  `co2_on`/`co2_off`), the alarm, the stored schedule and the manual mode,
  then drives the relay and LED. This runs every loop iteration, not only on
  new samples, so a command takes effect immediately.
- Commands: a FreeRTOS queue of size 4 holds incoming command JSON. Each
  command is parsed with cJSON, checked against the device ID and an
  `expires_at` within 15 s of the current clock, applied, and acknowledged
  with `applied` or `rejected` plus an error string.
- Telemetry: samples are queued in a 1,024-entry ring. On connection the
  client prefers the freshest sample, then replays the oldest. Buffered
  samples carry `measured_at` and `sample_age_ms` and are marked
  `buffered: true`. Samples older than 7 days are dropped. QoS 1 with a
  20 s retry timer.
- Clock: SNTP starts on IP acquisition. If the SNTP server is unreachable and
  the deployment sets `G11_CLOCK_HTTPS_URL` plus a CA certificate, the
  firmware reads the HTTPS `Date` header as a fallback source.

## 4.2 Backend

Source: `backend/server.py`, `backend/receiver.py`, `backend/storage.py`,
`backend/planning.py`, `backend/scheduler.py`, `backend/commands.py`,
`backend/access.py`, plus `common.py`. The backend is a single Python process
that starts a receiver thread, a scheduler thread and an HTTP server bound to
loopback.

- Receiver: subscribes to `g11/+/telemetry` and `g11/+/ack` over MQTT. Every
  frame is validated for size (at most 4 KiB), measurement ranges, the
  topic/device/source triple against the room configuration, and timing. A
  replayed sample must carry a valid `sample_id`, `sample_age_ms` within the
  7-day limit, and a `measured_at` no later than the receive time plus a
  10 s clock allowance.
- Storage: SQLite in WAL mode. Retention deletion runs on every insert by
  removing rows older than 7 days. The unique index
  `readings(source, sample_id)` rejects duplicates. The `latest` query picks
  the newest live (non-buffered) sample.
- Planning: builds 30-minute slots from the timetable plus 28 days of
  presence ratios, at least 12 samples per slot and at least 2 days of data,
  with a ratio at or above 65 percent. Lead time is 5, 10 or 15 minutes
  depending on the current threshold distance. Overrides are stored per
  source with an expiry.
- Scheduler: every 2 s per room, computes windows, merges overlapping
  intervals, and sends a schedule command with a revision larger than what
  the device reported. It skips the send when the device already reported the
  same revision, or when a previous command is still pending.
- Commands: `queue_command` writes a pending row, `deliver` publishes it and
  marks `send_failed` on broker failure, and the ACK path updates the row.
  The API exposes the last 10 commands.
- Access: scrypt password hashes, SQLite sessions with a fingerprint derived
  from role, rooms and password hash, so an account change invalidates open
  sessions. Rate limiting is in-process and the Nginx layer adds a second
  limit.

## 4.3 Dashboard

Source: `web/index.html`, `web/app.js`, `web/style.css`. Pure HTML, CSS and
JavaScript, in Vietnamese. The dashboard is the only UI the users see and
every feature is reachable without a developer.

- Sign-in form, session bar with logout.
- Overview of the building with per-room online status, filter by building,
  alert state, offline or fan running.
- Room detail with live metrics, presence, alarm state, fan control (auto or
  manual, on or off), and simulator scenario buttons when the room is a
  simulated device.
- Threshold card with the four control thresholds and the three alarm limits.
- Timetable editor, prediction list with lead times, and per-event override
  controls (cancel, custom window, restore).
- Charts with 1, 6, 24 hour and 7 day ranges, zoom and pan, keyboard support.
- Recent commands table showing who sent what and whether it was applied.
- Lecturer account management for managers.

## 4.4 Deployment artifacts

Source: `deploy/ubuntu/`. The install script, systemd units, Nginx configs,
Mosquitto configs, provisioning script and certificate renewal hook are all
committed. The provisioning script creates bootstrap and site secrets with
`umask 077`, write-once semantics, and keeps device credentials in
`bootstrap.json` which is root-readable only. The full runbook is in
Appendix K.

## 4.5 Key sequence diagrams

Telemetry with buffering and deduplication:

```mermaid
sequenceDiagram
    participant ESP as ESP32
    participant Broker as Mosquitto
    participant Rx as Receiver
    participant DB as SQLite
    participant UI as Dashboard
    ESP->>Broker: telemetry (sample_id, measured_at)
    Broker->>Rx: MQTT QoS 1 frame
    Rx->>Rx: validate size, ranges, topic/device/source
    Rx->>DB: INSERT ... ON CONFLICT DO NOTHING
    alt duplicate sample_id
        DB-->>Rx: 0 rows inserted
        Rx-->>Broker: nothing stored
    else new sample
        DB-->>Rx: 1 row inserted
        Rx->>UI: cache updated, /api/state shows new reading
    end
    Note over ESP,Broker: Wi-Fi outage: samples queue in RAM (max 1024)
    ESP->>Broker: buffered sample (measured_at, sample_age_ms)
    Rx->>DB: stored at observed capture time, not used for live state
```

Command with expiry and ACK:

```mermaid
sequenceDiagram
    participant UI as Dashboard
    participant API as Backend
    participant Broker as Mosquitto
    participant ESP as ESP32
    UI->>API: POST /api/commands (mode, fan, ...)
    API->>API: authz, validate, queue pending row
    API->>Broker: publish g11/<room>/command (id, target, expires_at)
    API-->>UI: 202 {id, status pending}
    Broker->>ESP: command
    ESP->>ESP: target check, expiry check, apply
    ESP->>Broker: ack {id, status applied}
    Broker->>API: ack frame
    API->>API: update command row
    UI->>API: GET /api/state (polls)
    API-->>UI: command status applied
```

Schedule sync with revisions:

```mermaid
sequenceDiagram
    participant S as Scheduler
    participant DB as SQLite
    participant B as Broker
    participant ESP as ESP32
    loop every 2 s per online room
        S->>DB: predictions + fan windows
        S->>DB: latest schedule command + device revision
        alt windows equal and revision matches
            Note over S: skip publish
        else revision differs or pending
            S->>DB: queue schedule command (revision = max(now, observed+1, last+1))
            S->>B: publish schedule
            B->>ESP: schedule
            ESP->>B: ack with schedule_revision
            B->>S: device reports new revision
        end
    end
```

## 4.6 Representative code excerpts

Hysteresis rule shared by the firmware and the simulator so the behaviour is
identical (source `common.py`):

```python
def automatic(fan, temperature, co2, config):
    if ((temperature is not None and temperature > config['temp_on']) or
            (co2 is not None and co2 > config['co2_on'])):
        return True
    if temperature is not None and co2 is not None:
        if temperature < config['temp_off'] and co2 < config['co2_off']:
            return False
    return fan
```

Deduplication at the storage layer (source `backend/storage.py`):

```python
CREATE UNIQUE INDEX IF NOT EXISTS reading_sample ON readings(
    json_extract(payload, '$.source'), json_extract(payload, '$.sample_id')
) WHERE json_extract(payload, '$.sample_id') IS NOT NULL;
```

Receiver validation of the topic/device/source triple (source
`backend/receiver.py`):

```python
if (not isinstance(payload, dict) or payload.get('device_id') != room.device_id
        or payload.get('source') != room.source):
    raise ValueError('Device does not match its room and source')
```

Command expiry and target check on the device (source
`firmware/sensor_console/telemetry.h`):

```cpp
const int64_t now = control::clockTime();
if (!now) return "Waiting for NTP";
if (!number(cJSON_GetObjectItemCaseSensitive(command, "expires_at"), now, now + 15, expires)) {
    return "Command expired or clock out of sync";
}
```

# 5. Testing and results

## 5.1 Test plan

The test plan has three levels, matching the course guidance for a clear test
plan and reproducible results.

| Level | What is tested | How | Evidence |
|---|---|---|---|
| Unit | Threshold and hysteresis rules, prediction, scrypt and session logic | Python unittest, isolated inputs | `tests/test_project.py`, `tests/test_access.py` |
| Integration | Receiver validation, deduplication, replay timing, end-to-end HTTP flows, schedule sync | Python unittest with in-process broker commands and temporary SQLite | `tests/test_receiver.py`, `tests/test_project.py` |
| Adverse and field | Latency on real hardware and browser, offline detection, malformed payloads, 7-day load, broker outage | Scripts in `evaluation/`, results in `evaluation/results/` | Files listed below |

The full unit plus integration suite passes on this machine:

```sh
python3 -m unittest discover -s tests -v
```

Recorded run: 17 tests, all passed, 81.974 s wall time.

## 5.2 Unit and integration results

| Test | What it proves |
|---|---|
| `test_hysteresis_and_missing_sensor` | Fan turns on above `temp_on` or `co2_on`, turns off only when both are below the off thresholds, and a missing CO₂ reading does not force the fan off while temperature alone can turn it on |
| `test_bad_threshold` | Invalid threshold pairs are rejected (`temp_off >= temp_on`, `co2_off >= co2_on`) |
| `test_manager_scope_across_buildings` | Managers see all rooms in their buildings, lecturers only their assigned rooms |
| `test_prediction_and_hysteresis_with_independent_input` | Prediction returns history-only candidates when no class is scheduled, and lead time depends on current thresholds |
| `test_managed_account_http` | Lecturer account creation, editing, disabling, and session revocation through HTTP |
| `test_full_flow` | End-to-end: scenario command, threshold behaviour, manual mode, sensor error, invalid config, config sync, history queries with bad ranges, offline and recovery |
| `test_permissions_and_room_isolation` | Anonymous requests get 401, lecturer cannot touch another room, config requires manager, logout invalidates the session |
| `test_schedule_edit_execute_cancel_restore_and_delete` | Timetable edit triggers a schedule command; cancel, restore, custom window and delete all change the device schedule |
| `test_persists_multiline_telemetry_once_and_reads_it_after_reopen` | Storage survives restart and keeps WAL consistency |
| `test_filters_invalid_retained_and_stale_samples` | Retained and stale frames are dropped |
| `test_skips_oversized_envelope_and_continues` | Oversized envelopes are skipped without killing the receiver |
| `test_replay_uses_capture_time_without_replacing_live_state` | Replayed samples land at capture time and do not overwrite the live reading |
| `test_queued_delivery_uses_device_time_and_rejects_invalid_timing` | `sample_age_ms` is validated and inconsistent timing is rejected |
| `test_ack_updates_only_matching_command_once` | An ACK updates exactly one matching command |
| `test_reopens_legacy_database_and_limits_history_points` | Legacy databases migrate and history stays capped at 600 points |
| `test_occupancy_history_preserves_hidden_transitions_and_gaps` | Presence history does not invent transitions during gaps |
| `test_sessions_persist_and_are_revoked_by_account_changes` | Sessions survive restart and are revoked on account change |

## 5.3 Hardware benchmark results

All numbers below come from a real ESP32 in a room, a real VPS over HTTPS/WSS
and a Firefox browser, measured with `evaluation/check_hardware_browser.mjs`.
The raw rows are in `evaluation/results/benchmark-cuoi-ky.csv` and the source
JSON files cited per requirement.

### NFR1: display latency (20 trials)

| Metric | Result |
|---|---|
| Trials within the 10 s target | 20/20 (`displayed_in_target`) |
| Capture to VPS (median / P95 / max) | 1.258 s / 1.901 s / 1.903 s |
| Capture to DOM (median / P95 / max) | 2.232 s / 2.262 s / 2.262 s |
| VPS to DOM (median / P95 / max) | 0.762 s / 1.008 s / 1.009 s |
| Min capture to DOM | 1.232 s |

Source: `evaluation/results/do-tre-hien-thi-thiet-bi-that.json` (started
2026-12-16T14:00:23Z) and the NFR1 rows of
`evaluation/results/benchmark-cuoi-ky.csv`. The chart `benchmark-cuoi-ky.png`
visualises the same rows.

### NFR2: fan command ACK (10 trials)

| Metric | Result |
|---|---|
| Commands applied | 10/10 |
| Command latency (median / P95 / max) | 1.448 s / 2.396 s / 2.396 s |
| Command latency (min) | 1.418 s |
| Fresh telemetry matched the requested state | 10/10 |
| ACK to telemetry observation (max) | 4.075 s |

Source: `evaluation/results/do-tre-quat-muc-h.json` (started
2026-12-16T16:03:03Z) and the NFR2 rows of
`evaluation/results/benchmark-cuoi-ky.csv`. An earlier run
(`do-tre-quat-thiet-bi-that.json`, started 2026-12-16T14:01:28Z) recorded a
max of 1.877 s, so the two runs bracket the expected latency.

### NFR3: offline detection

| Metric | Result |
|---|---|
| Time from last received sample to offline shown | 14.973 s |
| Time from offline shown to online again | 20.039 s |

Source: `evaluation/results/do-tre-offline-thiet-bi-that.json`. The 15 s
target is met with a margin of 27 ms. The local simulated demo recorded
15.5294 s (`do-tre-demo-local.json`), slightly above 15 s because the
dashboard polls every 1 s and the reported `last_received` is server time.

## 5.4 Field data profile

`evaluation/results/do-that-vps.json` profiles a live run against the VPS
(`data_origin: measured`).

| Metric | Value |
|---|---|
| First and last sample | 2026-12-12T18:01:13+07:00 to 2026-12-15T06:22:26+07:00 |
| Span | 60.35 h with gaps |
| Samples | 35,107 |
| Samples with all three measurements valid | 34,455 (98.14 percent) |
| Backfilled samples | 10,651 |
| Boots | 7 |
| Expected sequence received | 33,476 / 35,189 (95.13 percent) |
| Capture gaps over 15 s | 342 |
| Live receipt gaps over 15 s | 1,467 |
| Sensor error samples | 200 |
| CO₂ statuses | warmup 454, ok 34,468, uart_error 185 |
| CO₂ above 1,000 ppm | 3,489 (10.12 percent of valid CO₂ readings) |
| Temperature below 0 °C | 1 (single -12.3 °C outlier) |
| Presence detected | 35,106 of 35,107 |
| Capture to SQLite latency (median / P95) | 1.356 s / 3.34 s |

Commands observed in the same window: 1 `fan` applied, 1 `mode` applied,
1 `schedule` applied, 6 `schedule` pending, and 210 `schedule` rejected with
the reason `Waiting for NTP`. That rejection count is the clearest single
lesson in this report: before the device clock is valid, every schedule
command is wasted. The fix (Chapter 6 lessons) is to hold schedule delivery
until the clock is ready.

The chart `evaluation/results/do-that-theo-gio.png` shows the hourly field
profile.

## 5.5 Simulation comparison

The team ran simulations to answer questions the hardware cannot answer in a
semester: what happens with many class sizes, and how does pre-ventilation
compare with threshold-only control. All synthetic numbers below are labelled
`data_origin: synthetic` in the source files.

### Presence prediction (synthetic, 8 weeks, 336 slots)

| Method | Accuracy | Precision | Recall | F1 |
|---|---|---|---|---|
| Timetable only | 0.9256 | 0.8077 | 0.8630 | 0.8344 |
| Timetable + history | 0.9494 | 0.8256 | 0.9726 | 0.8931 |

Source: `evaluation/results/du-doan-hien-dien-kiem-tra.csv`. Adding history
moves recall from 0.8630 to 0.9726 with a small precision cost, which is the
behaviour the design intended: history catches the classes the timetable
missed.

### Storage load (synthetic 7 days)

| Metric | Result |
|---|---|
| Records | 120,960 |
| Step | 5 s |
| Batch insert | 0.764 s |
| Chart points returned | 600 |
| History query times | 295.01, 291.89, 294.68, 291.29, 297.92 ms |
| Median | 294.68 ms |
| Database size | 34,041,856 bytes |

Source: `evaluation/results/ket-qua-chay.json` (`storage` block) and
`tai-sqlite-7-ngay.csv.gz`.

### Offline 10 minutes (synthetic model)

| Metric | Result |
|---|---|
| Seconds offline | 600 |
| Max queued samples | 120 |
| Replayed samples | 120 |

Source: `evaluation/results/ket-qua-chay.json` (`offline` block) and
`evaluation/results/kich-ban-offline-10-phut.csv`. The model keeps the saved
windows and thresholds active during the outage, matching the firmware
behaviour. The team did not run a 10-minute offline test on real hardware, so
this remains a model result.

### Ventilation trials (synthetic, 120 trials)

The model calibrated its CO₂ dynamics from the measured field profile
(`temp_center_c` 25.4, `rh_center_pct` 71.8, `co2_p50` 656, `co2_p95` 1566,
noise and missing-probability from the real adjacent-delta statistics), then
compared threshold-only control with threshold plus pre-ventilation across
4 scenarios (recirculation, low, medium, high exchange), 3 class sizes
(20, 35, 50) and 5 seeds.

| Scenario | Trials where proactive improved entry CO₂ | Median entry CO₂ change | Median fan runtime change | Median empty-fan runtime change |
|---|---|---|---|---|
| Recirculation | 0/15 | no change | 0 | 0 |
| Low exchange | 9/15 | -53.6 ppm | +6.8 min | +7.0 min |
| Medium exchange | 12/15 | -133.4 ppm | +8.4 min | +11.0 min |
| High exchange | 12/15 | -200.6 ppm | +9.8 min | +15.0 min |

Source: `evaluation/results/ket-qua-thong-gio.csv` and
`mo-phong-thong-gio.csv.gz`. The comparison chart is
`evaluation/results/mo-phong-so-sanh.png`. Three honest readings:

- Proactive ventilation helps when the room actually exchanges air. In a
  sealed room (recirculation) it changes nothing, which is correct physics.
- The benefit grows with the exchange rate, and the median entry reduction
  reaches 200.6 ppm in the high-exchange case.
- The cost is measurable: 8 to 15 minutes of extra fan time per 2 h session,
  of which 7 to 15 minutes run with the room empty. This is the trade-off the
  manager must accept and it is why the timetable override exists.

## 5.6 Adverse scenarios

The team tested four adverse scenarios. Two were exercised on hardware and
two were modelled, and the report labels each one.

| Scenario | Type | Result |
|---|---|---|
| Network loss mid-run, 10 minutes | Modelled (`data_origin: synthetic`) | 120 samples queued, 120 replayed; thresholds and schedule stayed active (`evaluation/results/kich-ban-offline-10-phut.csv`) |
| Broker outage on hardware, 27 s | Measured | Device buffered and replayed 4 samples after reconnect; the same behaviour underpins the longer model case (`evaluation/render_report.py`, NFR5 evidence note) |
| Malformed data | Tested in unit tests | Receiver rejects invalid ranges, wrong topic/device/source, oversized payload, retained frames, stale frames |
| Load spike, 7 days at 5 s | Modelled on SQLite | 120,960 records, batch insert 0.764 s, history queries around 295 ms |

The 27 s broker outage replay is recorded in the evaluation script's NFR5
evidence note (`evaluation/render_report.py`, dated 13 December) and in the
retired results report in git history. It is the basis for the 10-minute
model. The team could not hold a 10-minute real outage during the exam
window, which is stated rather than hidden.

## 5.7 Circuit and lab verification

`evaluation/results/ket-qua-kiem-tra-mach-cuoi-ky.json` records a guided
circuit test on the physical sample.

| Item | Result |
|---|---|
| Guided relay on | 1.925 s |
| Guided relay off | 1.370 s |
| Relay trigger level | HIGH |
| Relay contact type | NO |
| Guided high-level on | 2.073 s |
| Guided high-level off | 2.004 s |
| Radar gate | 1 |
| Radar hold | 15 s |
| Tests passed | 16 |

A physical observer confirmed in that session that the fan spins when the
API sends On and stops when it sends Off. The blade start time was not
measured with a stopwatch, which is stated here as a measurement gap.

## 5.8 What failed and how it was diagnosed

A short list of the most instructive faults, with the full log in Appendix H.

1. Schedule commands rejected with `Waiting for NTP` before the device clock
   was valid. Diagnosed from the `command_rejections` field in
   `do-that-vps.json`. Fix: the firmware returns `Waiting for NTP` and the
   scheduler treats a rejected schedule as non-terminal, so it retries. The
   remaining improvement is to delay the first schedule delivery until the
   clock is valid.
2. CO₂ warm-up and UART errors. The 454 warm-up and 185 `uart_error` samples
   in the field profile are not data corruption, they are the sensor states
   the design chose to expose rather than hide.
3. One temperature outlier of -12.3 °C. The DHT22 occasionally reports an
   invalid frame; the receiver's range check (-40 to 80) accepted it, so it
   passed into history. The fix is a tighter plausibility check for a
   classroom, or cross-checking with the neighbouring samples.
4. Relay polarity mismatch on the real sample. The default firmware assumes
   an active-low relay. The real module was active-high, so
   `G11_RELAY_ACTIVE_HIGH 1` was needed. Diagnosed by watching the LED and
   fan with the serial monitor.
5. Presence pin mismatch. The sample wired the radar to GPIO32 while the
   firmware default is GPIO33. Fixed by `G11_PRESENCE_PIN 32` in
   `wifi_config.h` on that sample.
6. Local demo offline detection at 15.5294 s. Slightly above the 15 s target
   because the dashboard polls every 1 s. Accepted for the local demo; the
   hardware benchmark met the target.

# 6. Evaluation

## 6.1 Objectives versus achieved

| Objective | Target | Achieved | Evidence |
|---|---|---|---|
| Measure temperature, humidity, CO₂, presence every 5 s | 5 s cycle, errors reported as `co2_status` | Met | `do-that-vps.json` field profile, `co2_statuses` |
| Local control survives network loss | Thresholds and schedule execute offline | Met (model and short hardware outage) | `kich-ban-offline-10-phut.csv`, 27 s broker replay |
| Remote control safe | ID, target, 5 s expiry, ACK | Met | `telemetry.h`, `receiver.py`, NFR2 results |
| History bounded | 7 days, 600 points | Met | `storage.py`, `test_reopens_legacy_database_and_limits_history_points` |
| Prediction | 24 h, timetable plus history | Met on synthetic data, not field-validated | `du-doan-hien-dien-kiem-tra.csv` |
| Pre-ventilation | 5/10/15 min lead | Met on synthetic data | `ket-qua-thong-gio.csv` |
| NFR1 display latency | 10 s | Met (20/20) | `benchmark-cuoi-ky.csv` |
| NFR2 command ACK | 5 s | Met (10/10) | `benchmark-cuoi-ky.csv` |
| NFR3 offline detection | 15 s | Met on hardware (14.973 s) | `do-tre-offline-thiet-bi-that.json` |
| Public deployment | HTTPS, WSS, authenticated broker | Met | `deploy/ubuntu/`, README runbook |
| 7-day trial | Continuous live run | Not met | Only 60.35 h live data with gaps |

## 6.2 Strengths

- The four-layer architecture is explicit and every hop names its protocol.
- The device keeps acting when the network is down, which is the behaviour
  that distinguishes an IoT product from a remote-controlled demo.
- The command model is safe by construction: an expired or misrouted command
  is rejected on the device, not just filtered at the server.
- Deduplication by `sample_id` makes QoS 1 safe to use.
- The report separates measured, simulated and modelled data throughout.
- The security design covers the lifecycle, not just a login screen.
- The deployment is reproducible from a fresh Ubuntu instance.

## 6.3 Limitations

These are limitations the team knows about and documents rather than hides.

| Limitation | Impact | Mitigation available |
|---|---|---|
| No signed OTA or rollback | A bad firmware flash requires physical access | Document manual flashing; add signing in future work |
| No mutual TLS on the device hop | Device identity rests on username and password | Add client certificates |
| Single VPS, single backend process | No failover | Document restart recovery; HA is future work |
| 7-day continuous live trial not completed | Reliability claims rest on 60.35 h plus models | Run the full 7-day trial |
| No ground-truth presence labels | Presence accuracy is synthetic only | Label a recorded session manually |
| No sensor calibration reference | Absolute CO₂ values are approximate | Cross-check with a reference meter |
| Admin action audit logging incomplete | Manager actions are not logged in an immutable store | Add an audit table |
| Privacy basis for occupancy data incomplete | Occupancy is personal data under the 2025 Vietnamese law on personal data protection | Add consent notices and a deletion path |
| Domain and room IDs fixed in deploy scripts | Re-deployment to another domain needs edits | Parameterise in a future revision |
| No automated firewall configuration | Operator must open ports manually | Document or script in future work |

## 6.4 Cost and TCO

Costs are in VND and are estimates the group must verify against actual
receipts before submission. The component prices follow typical Vietnamese
retail levels in 2026, the VPS and maintenance rates are assumptions, and the
sensitivity scenarios exist to show how the answer moves when those
assumptions move. Chapter 1 warns that OpEx is systematically underestimated,
so the table states both.

### CapEx (initial investment, one hardware room)

| Item | Estimated cost (VND) |
|---|---|
| ESP32 dev module | 120,000 |
| DHT22 | 90,000 |
| MH-Z19/C8 CO₂ module | 320,000 |
| LD2420 mmWave radar | 110,000 |
| Relay module | 35,000 |
| Alarm LED, resistors, wires, cable | 60,000 |
| Enclosure and mounting | 50,000 |
| 5 V power supply | 60,000 |
| Total hardware CapEx | 845,000 |

The VPS and the dashboard are software CapEx of zero for this project because
the team uses free tiers and open-source components, but the operations cost
below is the real price. The detailed per-component list is in Appendix B and
uses the same numbers.

### OpEx (annual operating cost)

| Item | Estimated annual cost (VND) |
|---|---|
| VPS rental (small Ubuntu instance) | 2,400,000 |
| Domain (one year) | 300,000 |
| Electricity for the device (5 W, 24/7) | 130,000 |
| Maintenance time (2 h/month at 150,000/h) | 3,600,000 |
| Certificate renewal | 0 (Let's Encrypt) |
| Total OpEx | 6,430,000 |

Five-year TCO: 845,000 + 5 × 6,430,000 = 32,995,000 VND, of which OpEx is
97.4 percent. This matches the Chapter 1 warning that OpEx dominates in
self-hosted systems.

### Sensitivity scenarios

The arithmetic is stated so the group can plug in their own numbers.

| Scenario | Assumptions | Five-year TCO | Note |
|---|---|---|---|
| Base | 1 room, VPS 2,400,000/year, maintenance 2 h/month | 845,000 + 5 × 6,430,000 = 32,995,000 VND | OpEx 97.4 percent of the total |
| Scale to 10 rooms | 11 devices, same VPS, maintenance 4 h/month, electricity for 11 devices: OpEx 2,400,000 + 300,000 + 1,430,000 + 7,200,000 = 11,330,000/year | 11 × 845,000 + 5 × 11,330,000 = 65,945,000 VND | Hardware CapEx grows linearly, maintenance is the dominant OpEx term |
| Managed cloud instead of VPS | Cloud IoT service plus managed database at 3,000,000 VND/month, maintenance 1 h/month: OpEx 36,000,000 + 300,000 + 130,000 + 1,800,000 = 38,230,000/year | 845,000 + 5 × 38,230,000 = 191,995,000 VND | Cost moves from maintenance to subscription; this is what the Chapter 1 CapEx/OpEx trade-off looks like in practice |

## 6.5 Security audit

The audit compares the implementation against the course frameworks. Appendix
J contains the full twelve-item checklist with evidence.

| Framework | Coverage | Notes |
|---|---|---|
| OWASP IoT Top 10 (2018) | I1 credentials: per-device MQTT passwords, no defaults; I2 insecure services: only 80/443 public, listeners loopback; I3 interfaces: REST authorization checked per query; I5 no update mechanism (gap); I6 personal data: gap documented | The most exposed item is I5 |
| ETSI EN 303 645 | 5.1 no universal defaults: met; 5.3 software update: gap; 5.4 secure parameter storage: met (root-protected write-once files); 5.5 secure communication: met (TLS); 5.6 minimized attack surface: met; 5.8 personal data: gap; 5.9 resilience: met; 5.13 input validation: met | Two gaps documented |
| NIST IR 8259A | Device identification: device IDs and per-device credentials; configuration: thresholds via commands with expiry; data protection: TLS, retention; logical access: ACLs and roles; software update: gap; cybersecurity state awareness: partial (no audit log) | Software update is the missing capability |
| Vietnam 2025 Law on Personal Data Protection | Occupancy data is personal data; the system has no consent notice, no deletion request path, and no explicit legal basis statement | Documented as a gap, not as compliance |

## 6.6 Lessons learned

- Design the four layers and the protocol per hop before choosing parts. The
  team spent one evening on the hop table and it settled every later
  argument.
- A requirement is only real when it has a number and a test method. The
  10 s, 5 s and 15 s targets made the hardware benchmark meaningful.
- QoS 1 is at least once, so the `sample_id` deduplication is not optional.
- PUBACK is not an application ACK. The device needed a separate ACK topic
  with its own status and error string.
- Clock discipline is a real engineering problem. The `Waiting for NTP`
  rejections in the field data are the visible cost of ignoring it.
- Storing the capture time, not the receive time, is what keeps history
  meaningful after an outage.
- The security checklist from Chapter 4 is a checklist for a reason: the
  team found three gaps (OTA signing, audit logging, privacy basis) that the
  design had not consciously considered until the checklist forced the
  question.
- Handover is a deliverable, not a courtesy. Writing the runbook in Appendix
  K exposed two ambiguities in the deployment script that had to be fixed.

# 7. Conclusion and future work

## 7.1 Summary

The group built and deployed a four-layer IoT system for classroom
environment monitoring and proactive ventilation. The system measures four
quantities per room every 5 s, keeps the fan under local control that
survives network loss, protects remote control with IDs, targets and expiry,
deduplicates telemetry, stores seven days of history per room, predicts
occupancy from the timetable plus history, and pre-ventilates before class.
The device, backend and dashboard were all built by the group, and the
deployment was automated with a two-step script on a real VPS.

The measured evidence supports the three headline non-functional targets.
Simulated models support the prediction and ventilation claims, and the
report labels them as models rather than field measurements.

## 7.2 Individual and team learning statements

These statements are placeholders for each member to personalise before
submission. The course expects a statement of what each member learned, not a
generic list.

- Device lead: TO FILL. Expected topics: sensor selection criteria, hysteresis
  tuning, radar hold time, UART framing, NVS persistence.
- Backend lead: TO FILL. Expected topics: SQLite schema and indexes, dedup
  with QoS 1, prediction windows, scheduler idempotence.
- Interface lead: TO FILL. Expected topics: charting 600 points, polling
  cycles, accessibility, Vietnamese UI.
- Deployment and security lead: TO FILL. Expected topics: Nginx TLS, Mosquitto
  ACLs, systemd hardening, write-once provisioning.

## 7.3 Roadmap

| Item | Priority | Rationale |
|---|---|---|
| Signed OTA and rollback | High | Removes the largest security gap; enables safe firmware updates without physical access |
| Mutual TLS on the device hop | High | Strengthens device identity beyond credentials |
| Complete the 7-day continuous trial | High | Converts modelled reliability into measured reliability |
| Admin action audit log | Medium | Supports accountability and the handover checklist |
| Privacy notices and deletion path | High | Required by the 2025 Vietnamese personal data law |
| Docker Compose or parameterised install | Medium | Easier rebuild for another team |
| Mobile UI | Low | Convenience, not a requirement |
| Sensor calibration against a reference meter | Medium | Improves absolute CO₂ accuracy |
| Multi-building scaling study | Medium | Tests the single-VPS assumption before it breaks |

# 8. Teamwork and project management

## 8.1 Role allocation by architecture layer

The course recommends splitting the team by layer so each member owns a
deliverable and can defend it. The team followed this split, and the roster
above records it. In addition, the group agreed that every member should be
able to answer questions on any part, which is why the fault log in Appendix
H is written from the point of view of the person who diagnosed the issue.

## 8.2 Git workflow and work log

The repository history shows four commits, all by one author in this working
copy:

- `719dd6f` 2026-11-12 hello
- `724d9cb` 2026-12-18 complete the system and update operations documentation
- `ec60891` 2026-12-18 document architecture and IoT communication design
- `8976ea0` 2026-12-19 new doc

The work log is maintained through these commits plus the evaluation result
files, each of which records its capture time and origin. The team should add
a per-member work log table here before submission.

## 8.3 Meetings

Meeting minutes are not stored in this repository. The team should attach or
link the minutes before submission.

## 8.4 Risk register

| Risk | Likelihood | Impact | Mitigation applied | Remaining |
|---|---|---|---|---|
| Hardware arrives late or breaks | Medium | High | Wokwi models for sensors; simulator for all other rooms | Keep a spare ESP32 |
| CO₂ sensor misreads | Medium | Medium | `co2_status` values, receiver validation, model calibration from real data | Reference meter |
| Network outage during demo | Medium | Medium | Local demo mode, device buffering, offline label | N/A |
| Secrets leak into git | Low | High | `.gitignore` covers `data/`, `wifi_config.h`, `.env`, logs; secrets live in `bootstrap.json` on the VPS | Keep the rule |
| VPS misconfiguration | Medium | Medium | Two-step install script with rollback of the WSS listener on restart failure | Parameterise the domain |
| Time overrun near submission | High | High | Ten-step plan with per-step acceptance criteria; two checkpoints | Stay on the reference schedule |

## 8.5 Peer assessment

Peer assessment results are not recorded in this repository. The table in the
front matter is the place to fill them in.

# 9. References

Course materials:

1. IT4735E IoT and Applications, Chapter 1, IoT foundations and economics.
   Course slides, SoICT, HUST, 2026.
2. IT4735E IoT and Applications, Chapter 2, IoT architecture, sensing,
   protocols, data and edge computing. Course slides, SoICT, HUST, 2026.
3. IT4735E IoT and Applications, Chapter 3, Building IoT systems (device,
   network, service, deployment). Course slides, SoICT, HUST, 2026.
4. IT4735E IoT and Applications, Chapter 4, Security and lifecycle management.
   Course slides, SoICT, HUST, 2026.
5. IT4735E IoT and Applications, Chapter 5, IoT project and assessment.
   Course slides, SoICT, HUST, 2026.

Standards and specifications:

6. OASIS. MQTT Version 3.1.1. OASIS Standard, 2014.
7. IETF RFC 6455. The WebSocket Protocol, 2011.
8. SQLite. SQLite documentation, https://sqlite.org/docs.html.
9. IETF RFC 8446. The Transport Layer Security (TLS) Protocol Version 1.3,
   2018.

Security and privacy:

10. OWASP Internet of Things Top 10, 2018.
11. ETSI EN 303 645 V3.1.3 (2024-09). Cyber Security for Consumer Internet of
    Things: Baseline Requirements.
12. NIST IR 8259A. Foundational Cybersecurity Activities for IoT Device
    Manufacturers, 2020.
13. Vietnam. Law on Personal Data Protection, 2025.

Environmental guidance:

14. ASHRAE. Ventilation for Acceptable Indoor Air Quality (Standard 62.1).
    American Society of Heating, Refrigerating and Air-Conditioning Engineers.

Software and libraries:

15. Espressif. ESP-IDF MQTT client and Arduino ESP32 core 4.0.0
    documentation.
16. Adafruit. DHT sensor library documentation.
17. Mosquitto. MQTT broker documentation, https://mosquitto.org/.
18. Nginx. HTTP and WebSocket proxying documentation,
    https://nginx.org/en/docs/.
19. Let's Encrypt. Certificate documentation, https://letsencrypt.org/.

Project artifacts:

20. Group 11 repository. `README.md` for the system overview and deployment
    runbook.
21. Group 11 repository. `evaluation/` scripts and `evaluation/results/`
    datasets cited throughout this report.

---

# Appendix A: Requirements tables

Full requirement tables with verification methods. The chapter 2 tables give
the summary; this appendix is the acceptance reference.

## A.1 Functional requirements

| ID | Requirement | Verification method | Evidence |
|---|---|---|---|
| FR1 | Measure temperature, humidity, CO₂ and presence every 5 s | Read a stream of 20 samples and confirm the timestamp spacing is 5 s ± 2 s | `evaluation/results/do-that-vps.json` (capture_interval_s p50 5.201) |
| FR2 | Report CO₂ state as `ok`, `warmup`, `uart_error`, `out_of_range` | Boot the device and inspect the first 200 samples; confirm warm-up then transitions | `do-that-vps.json` (`co2_statuses` warmup 454, ok 34,468, uart_error 185) |
| FR3 | Keep the fan under local hysteresis control offline | Set the room offline (unplug Wi-Fi), force a high threshold, and observe the fan | `tests/test_project.py::test_hysteresis_and_missing_sensor`, 27 s broker replay (`evaluation/render_report.py` NFR5 note) |
| FR4 | Switch auto or manual, manual on and off | Send `mode` and `fan` commands; check ACK and telemetry | `evaluation/results/do-tre-quat-muc-h.json` |
| FR5 | Store thresholds and schedule in NVS | Reboot the device with the broker offline and confirm the threshold and window survive | `firmware/sensor_console/control.h::begin` |
| FR6 | Buffer up to 1,024 samples and replay | Force a network outage, reconnect, verify the receiver stores replayed samples at capture time | `tests/test_receiver.py::test_replay_uses_capture_time_without_replacing_live_state` |
| FR7 | Publish telemetry QoS 1 with unique `sample_id` | Subscribe to the topic, capture two boots, confirm no duplicate `sample_id` | `do-that-vps.json` (`modern_sequence_received`) |
| FR8 | Apply a command only for the correct target and unexpired | Send a command with a wrong `target` or `expires_at` in the past; expect rejection | `telemetry.h::apply`, `tests/test_receiver.py::test_ack_updates_only_matching_command_once` |
| FR9 | Send an ACK for every command | Send each command type and observe an ACK | `benchmark-cuoi-ky.csv` NFR2 rows |
| FR10 | Sync fan windows with a monotonic revision, max 32 windows | Edit a timetable, observe a schedule command with a higher revision; add 33 windows and confirm the limit | `tests/test_project.py::test_schedule_edit_execute_cancel_restore_and_delete` |
| FR11 | Predict occupancy for the next 24 h | POST a timetable entry and GET `/api/plan`; confirm the window appears | `tests/test_project.py::test_prediction_and_hysteresis_with_independent_input` |
| FR12 | Dashboard with live status, history, control, thresholds, timetable, accounts | Manual UI walkthrough (Appendix G) | `web/index.html`, demo script |
| FR13 | Manager per building, lecturer per room | Try to access another room as a lecturer; expect 403 | `tests/test_project.py::test_permissions_and_room_isolation` |
| FR14 | Keep 7 days and delete older | Insert synthetic 7-day data, query, confirm the count and the deletion | `tests/test_receiver.py::test_reopens_legacy_database_and_limits_history_points`, `ket-qua-chay.json` storage block |

## A.2 Non-functional requirements

| ID | Requirement | Target | Verification method | Evidence |
|---|---|---|---|---|
| NFR1 | New sample visible on the dashboard within 10 s | 10 s, 20/20 | Browser automation measures capture to DOM | `benchmark-cuoi-ky.csv` NFR1: 20/20, max 2.262 s |
| NFR2 | Command ACK within 5 s and telemetry matches | 5 s, 10/10 | Browser automation measures click to label | `benchmark-cuoi-ky.csv` NFR2: 10/10, max 2.396 s |
| NFR3 | Offline detection within 15 s | 15 s | Browser automation measures last received to offline shown | `do-tre-offline-thiet-bi-that.json`: 14.973 s |
| NFR4 | Retention 7 days, history max 600 points | 7 days, 600 | Storage tests and synthetic 7-day load | `tests/test_receiver.py`, `ket-qua-chay.json` |
| NFR5 | Authorisation isolation between rooms | No cross-room access | HTTP tests attempt cross-room operations | `tests/test_permissions_and_room_isolation` |

## A.3 Use cases (full)

| Use case | Precondition | Main flow | Postcondition | Exceptions |
|---|---|---|---|---|
| UC1 Monitor a room | User signed in, room assigned | Open the room, see live metrics, online status, alarm state | None | Offline label after 15 s without samples |
| UC2 Override the fan | Room online and in firmware mode | Switch to manual, click fan on/off, see pending then applied | Fan state matches | Command rejected if not in manual mode |
| UC3 Change thresholds | Manager role | Open threshold card, edit, save | Command queued, device applies | Invalid values return 400 |
| UC4 Schedule a class | Manager role | Add timetable entry, see prediction and lead time | Windows synced | Overrides cancel, customise or restore |
| UC5 Manage lecturer accounts | Manager role | Create, edit, disable, assign rooms | Account updated, sessions revoked | Password shorter than 12 characters rejected |
| UC6 Recover from an outage | Device buffering | Reconnect, replay buffered samples | History stays aligned to capture time | Samples older than 7 days are dropped |

# Appendix B: Bill of materials

Prices are indicative Vietnamese retail prices at 2026 levels, in VND. The
decisive spec column records the property that drove the choice.

| Component | Decisive specification | Qty | Unit price | Line total | Reason for choice |
|---|---|---|---|---|---|
| ESP32 Dev Module | Wi-Fi 2.4 GHz, 34 GPIO, 3.3 V, USB 5 V | 1 | 120,000 | 120,000 | Built-in Wi-Fi, enough pins for three sensors and two outputs, mature Arduino core |
| DHT22 | -40 to 80 °C, 0 to 100 percent RH, one-wire | 1 | 90,000 | 90,000 | Cheap, adequate resolution, single GPIO |
| CO₂ module MH-Z19 or C8 | 0 to 5,000 ppm, UART 9600 8N1, 180 s warm-up | 1 | 320,000 | 320,000 | Direct CO₂ measurement, the quantity that drives the problem |
| LD2420 mmWave radar | Digital presence output with configurable gate and hold | 1 | 110,000 | 110,000 | Presence without images, privacy friendly, works through clothing |
| Relay module | Opto-isolated, 5 V coil, NO contact, configurable trigger level | 1 | 35,000 | 35,000 | Standard fan control, simple state model |
| Alarm LED | 5 mm LED, 330 ohm resistor | 1 | 10,000 | 10,000 | Visible alarm in the room |
| Dupont wires, protoboard | Mixed lengths | 1 set | 30,000 | 30,000 | Wiring |
| Enclosure and mounting | Printed or ABS box, wall mount | 1 | 50,000 | 50,000 | Field installation |
| 5 V 2 A power supply | Wall adapter, USB or barrel | 1 | 60,000 | 60,000 | Device power |
| Micro USB cable | Data capable | 1 | 20,000 | 20,000 | Firmware flashing |
| **Total hardware CapEx per room** | | | | **845,000** | |
| VPS Ubuntu (existing) | 1 vCPU, 1 GB RAM, 25 GB SSD | 1 | 0 (project) | 0 | Software CapEx only; the rental appears in OpEx |
| Ubuntu, Nginx, Mosquitto, Python | Ubuntu 24.04, Nginx, Mosquitto 2.x, Python 3.10+ | 1 | 0 (open source) | 0 | Free and reproducible |

# Appendix C: Architecture diagram

The diagram below is the as-built architecture. Labels note what the team
built versus reused.

```mermaid
flowchart TB
    subgraph L1["Layer 1: device (built by the team)"]
        direction LR
        S1["DHT22 (built-in library, Adafruit)"] --- E1["ESP32 (built firmware)"]
        S2["CO₂ UART module (built parser)"] --- E1
        S3["LD2420 (digital input)"] --- E1
        E1 --- A1["Relay module (built logic)"]
        E1 --- A2["Alarm LED"]
    end
    subgraph L2["Layer 2: network (existing infrastructure)"]
        W["Wi-Fi 2.4 GHz AP<br/>Internet"]
    end
    subgraph L3["Layer 3: server (built config and scripts, reused software)"]
        N["Nginx (reused)<br/>TLS 1.2/1.3, ACME, rate limit"]
        M["Mosquitto (reused)<br/>ACL and passwd files (built)"]
        P["Backend Python (built)<br/>REST, receiver, scheduler"]
        D[("SQLite (reused)<br/>schema (built)")]
        N -->|"WSS to 127.0.0.1:18885"| M
        N -->|"HTTP to 127.0.0.1:18081"| P
        P <-->|"MQTT to 127.0.0.1:18884"| M
        P <-->|"SQL"| D
    end
    subgraph L4["Layer 4: application (built)"]
        B["Dashboard web (built)"]
    end
    E1 <-->|"MQTT over WSS /mqtt, TLS"| N
    E1 <-->|"Wi-Fi"| W
    W <--> N
    B <-->|"HTTPS REST/JSON"| N
```

Built versus reused summary:

| Component | Status | Notes |
|---|---|---|
| Firmware | Built | `firmware/sensor_console/*`, about 800 lines |
| Backend | Built | `backend/*.py`, ~1,000 lines, stdlib only |
| Dashboard | Built | `web/*`, ~1,300 lines, pure HTML/CSS/JS |
| Deployment scripts | Built | `deploy/ubuntu/*` |
| Nginx, Mosquitto, SQLite, Python | Reused | Configuration and glue written by the team |
| MQTT broker security | Built | passwd and ACL files generated by `provision.py` |

# Appendix D: Wiring diagram and pin table

The wiring below matches the physical sample in Phòng 101. The repository
default differs in two places, so both rows are listed.

| Component | Repository default | Installed sample | Note |
|---|---|---|---|
| DHT22 data | GPIO27 | GPIO27 | One-wire, 10k pull-up |
| CO₂ UART RX | GPIO16 | GPIO16 | 9600 8N1 |
| CO₂ UART TX | GPIO17 | GPIO17 | 9600 8N1 |
| LD2420 output | GPIO33 | GPIO32 (`G11_PRESENCE_PIN 32`) | Input pull-down |
| Relay control | GPIO26, active LOW | GPIO26, active HIGH (`G11_RELAY_ACTIVE_HIGH 1`) | Relay module triggers on HIGH |
| Relay contact | Normally open | Normally open | Verified in `ket-qua-kiem-tra-mach-cuoi-ky.json` |
| Alarm LED | GPIO25 | GPIO25 | Digital output, 330 ohm series resistor |

Wiring diagram (as installed in the real sample):

```mermaid
flowchart LR
    subgraph ESP32
        P27["GPIO27"]
        P16["GPIO16 (RX)"]
        P17["GPIO17 (TX)"]
        P32["GPIO32"]
        P26["GPIO26"]
        P25["GPIO25"]
        G["GND"]
        V3["3V3"]
        V5["5V"]
    end
    DHT["DHT22<br/>data, VCC, GND"] --- P27
    DHT --- V3
    DHT --- G
    CO2["CO₂ module<br/>TX, RX, VCC, GND"] ---|"TX → RX"| P16
    CO2 ---|"RX → TX"| P17
    CO2 --- V5
    CO2 --- G
    RADAR["LD2420<br/>OT2 out, VCC, GND"] --- P32
    RADAR --- V5
    RADAR --- G
    RELAY["Relay module<br/>IN, VCC, GND, NO, COM"] --- P26
    RELAY --- V5
    RELAY --- G
    RELAY --- FAN["Classroom fan"]
    LED1["Alarm LED<br/>+ 330 ohm"] --- P25
    LED1 --- G
```

Photographs of the installed sample are not stored in this repository and
must be added by the group before submission.

# Appendix E: Database schema

Three SQLite files live in `DATA_DIR`: one per room plus `accounts.sqlite`.

## E.1 Per-room schema

```sql
PRAGMA journal_mode=WAL;

CREATE TABLE IF NOT EXISTS readings(
    id INTEGER PRIMARY KEY,
    received REAL,          -- when the backend accepted the frame
    payload TEXT,           -- JSON telemetry, verbatim
    observed REAL           -- capture time for buffered samples, else NULL
);
CREATE INDEX IF NOT EXISTS readings_time ON readings(received);
CREATE INDEX IF NOT EXISTS readings_device_time ON readings(
    json_extract(payload, '$.source'),
    json_extract(payload, '$.device_id'),
    received
);
CREATE UNIQUE INDEX IF NOT EXISTS reading_sample ON readings(
    json_extract(payload, '$.source'),
    json_extract(payload, '$.sample_id')
) WHERE json_extract(payload, '$.sample_id') IS NOT NULL;
CREATE INDEX IF NOT EXISTS readings_observed_time
    ON readings(coalesce(observed, received));

CREATE TABLE IF NOT EXISTS commands(
    id TEXT PRIMARY KEY,
    created REAL,
    payload TEXT,
    status TEXT,            -- pending, applied, rejected, timeout, send_failed
    response TEXT
);

CREATE TABLE IF NOT EXISTS timetable(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    start INTEGER NOT NULL, -- Unix seconds, UTC
    end INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS presence(
    source TEXT NOT NULL,
    slot INTEGER NOT NULL,  -- Unix seconds at a 30-min boundary
    samples INTEGER NOT NULL,
    occupied INTEGER NOT NULL,
    PRIMARY KEY(source, slot)
);
CREATE TABLE IF NOT EXISTS plan_overrides(
    source TEXT NOT NULL,
    key TEXT NOT NULL,      -- class-<id> or history-<slot>
    expires INTEGER NOT NULL,
    start INTEGER,          -- NULL means cancelled
    end INTEGER,
    PRIMARY KEY(source, key)
);
CREATE TABLE IF NOT EXISTS plan_leads(
    source TEXT NOT NULL,
    key TEXT NOT NULL,
    start INTEGER NOT NULL,
    seconds INTEGER NOT NULL,
    PRIMARY KEY(source, key, start)
);
CREATE TABLE IF NOT EXISTS schedule_commands(
    source TEXT NOT NULL,
    revision INTEGER NOT NULL,
    id TEXT NOT NULL,
    PRIMARY KEY(source, revision)
);
```

## E.2 Accounts schema

```sql
CREATE TABLE IF NOT EXISTS lecturers(
    name TEXT PRIMARY KEY,
    rooms TEXT NOT NULL,          -- JSON array of room ids
    password_hash TEXT NOT NULL,  -- salt:hash, scrypt
    enabled INTEGER NOT NULL CHECK(enabled IN (0, 1))
);
CREATE TABLE IF NOT EXISTS sessions(
    token_hash TEXT PRIMARY KEY,  -- sha256 of the cookie token
    username TEXT NOT NULL,
    fingerprint TEXT NOT NULL,    -- sha256 of role, rooms, password hash
    expires REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS sessions_user ON sessions(username);
CREATE INDEX IF NOT EXISTS sessions_expiry ON sessions(expires);
```

## E.3 Index to query mapping

| Index | Serves which query | Why it matters |
|---|---|---|
| `readings(received)` | Retention deletion by time | Keeps the delete scan bounded |
| `readings(source, device_id, received)` | `/api/state` latest reading, receiver filtering | Picks the newest live sample for a room |
| `readings(source, sample_id)` (unique) | Deduplication on insert | Rejects a QoS 1 duplicate without a table scan |
| `readings(coalesce(observed, received))` | `/api/history` range scan | Makes history bounded by capture time |
| `presence(source, slot)` (primary key) | Historical occupancy ratios | Direct lookup per slot |
| `sessions(token_hash)` (primary key) | Cookie authentication | One indexed lookup per request |
| `sessions(username)`, `sessions(expires)` | Revocation and expiry cleanup | Deletes stale sessions efficiently |

# Appendix F: API endpoint list

All paths are relative to the dashboard origin. Authentication uses the
session cookie unless noted. All mutating requests require a JSON body of at
most 4,096 bytes and an `Origin` header matching the public origin on the VPS.

| Method | Path | Parameters | Success | Errors | Permission |
|---|---|---|---|---|---|
| GET | `/` | none | 200 HTML | - | public |
| GET | `/app.js`, `/style.css` | none | 200 JS/CSS | - | public |
| POST | `/api/login` | JSON `{username, password}` | 200, sets cookie | 401, 429 | public, rate limited |
| POST | `/api/logout` | none | 200, clears cookie | - | public |
| GET | `/api/rooms` | none | 200 overview | 401 | signed in |
| GET | `/api/state` | `room` | 200 state, commands | 401, 403 | signed in with room access |
| GET | `/api/history` | `hours` or `start`, `end`, `room` | 200 samples array | 401, 403, 400 | signed in with room access |
| GET | `/api/plan` | `room` | 200 timetable, predictions, windows, sync | 401, 403 | signed in with room access |
| POST | `/api/commands` | JSON `{type, value}` | 202 `{id, status: pending}` | 401, 403, 400, 409, 503 | signed in with room access; `config` and `scenario` need manager |
| GET | `/api/accounts` | none | 200 rooms and lecturer accounts | 401, 403 | manager |
| POST | `/api/accounts` | JSON lecturer payload | 201 account | 400, 403, 409 | manager |
| PUT | `/api/accounts/<name>` | JSON lecturer payload | 200 account | 400, 403, 404 | manager |
| POST | `/api/timetable` | JSON `{title, start, end}` | 201 `{id}` | 400, 403 | manager |
| PUT | `/api/timetable/<id>` | JSON `{title, start, end}` | 200 `{id}` | 400, 403, 404 | manager |
| DELETE | `/api/timetable/<id>` | none | 200 `{id}` | 403, 404 | manager |
| PUT | `/api/plan/<key>` | JSON `{action: cancel\|custom\|restore, start?, end?}` | 200 `{key}` | 400, 403, 404 | manager |

Postman collection: not included in the repository. The group should export
one from the endpoint list above before submission. The executable HTTP test
coverage exists in `tests/test_project.py` (cookie handling, error codes,
permission checks), so the endpoint behaviour is covered by code.

# Appendix G: Interface screenshots and demo script

## G.1 Screens to capture

The repository contains no screenshots. Capture the following before
submission and embed the images in this section with captions.

| Screen | What it shows | Caption suggestion |
|---|---|---|
| Sign-in | Login form | "Sign-in form, Vietnamese UI" |
| Building overview | Room table with online status and filters | "Overview of Tòa A with two rooms" |
| Room detail, live | Metrics, presence, alarm, fan state, device status | "Phòng 101 live view" |
| Fan control | Auto and manual buttons, command status | "Manual fan control with ACK status" |
| Threshold card | Four thresholds and three alarm limits | "Threshold editing" |
| Timetable and plan | Timetable editor, predictions, lead times, overrides | "Timetable and predicted ventilation windows" |
| Charts | 1, 6, 24 hour and 7 day ranges with zoom | "Seven-day history with 600-point cap" |
| Account management | Lecturer list and form | "Lecturer account management for managers" |
| Recent commands | Table of commands with result | "Recent commands with applied or rejected status" |

## G.2 Demo script

The demo runs locally in about five minutes and works without the VPS.

```sh
python3 run.py
# open http://127.0.0.1:8080
# sign in as quanly / quanly-demo (demo credentials from README)
```

Demo flow:

1. Show the building overview with `room01` and `room02` online.
2. Open Phòng 101, show live metrics and the connection status.
3. Send a `high` scenario command. Show the fan turning on from the
   threshold rule.
4. Send a `normal` scenario command. Show the fan turning off.
5. Switch to manual mode and toggle the fan. Show the command status change
   to applied.
6. Change the CO₂ on threshold to 700 ppm and save. Show the config sync in
   the telemetry payload.
7. Add a timetable entry 5 minutes in the future. Show the prediction window
   and the lead time.
8. Open the charts and switch to 1 hour, 6 hours and 7 days.
9. Show the recent commands table with the applied statuses.
10. Sign in as `giangvien` and show that only Phòng 101 is visible.
11. Try a config command as the lecturer. Show the 403.

Fallback demo: if the ESP32 is not available, the simulator covers every
feature. If the VPS is not available, `run.py` covers everything locally.

Backup video: record the above flow once as a screen recording with voice
over and store it outside this repository.

# Appendix H: Fault log and lessons learned

Each entry records what was observed, what the team concluded, what was
changed, and which course concept it illustrates. Entries marked
"reconstructed" were not logged at the time and were written after the fact
from the evidence files.

## H.1 Schedule commands rejected before the clock is valid

| Field | Detail |
|---|---|
| Symptom | 210 schedule commands with status `rejected` and error `Waiting for NTP` in the VPS database |
| When | During the 60.35 h field profile window, 2026-12-12 to 2026-12-15 |
| Diagnosis | The device boots without a valid clock. `control::clockTime()` returns 0 until SNTP or the HTTPS Date header succeeds. The firmware rejects any command that requires an expiry check until then. The scheduler keeps publishing. |
| Fix | The scheduler treats a rejected schedule as non-terminal and retries. The device returns `Waiting for NTP` as an explicit error string. |
| Remaining improvement | Delay the first schedule delivery until the device reports a valid clock, or include a clock status in the telemetry payload so the scheduler can wait deliberately. |
| Lesson | Time discipline is a distributed-systems concern, not a convenience. The course Chapter 3.3 material covers SNTP; the team learned it from the data. |
| Course concept | Chapter 3.3 clock synchronisation; Chapter 4 lifecycle. |

## H.2 CO₂ warm-up and UART errors are normal, not faults

| Field | Detail |
|---|---|
| Symptom | 454 `warmup` and 185 `uart_error` samples in the field profile |
| When | First 3 minutes after each of 7 boots, plus intermittent UART noise |
| Diagnosis | NDIR CO₂ modules need thermal stability. UART noise produces invalid checksums. The firmware distinguishes these states instead of reporting 0 ppm. |
| Fix | `co2_status` values, receiver validation, and the dashboard showing `co2: null` rather than a fake number. |
| Lesson | Sensor failure modes are part of the data model. Hiding them makes the data unusable for prediction. |
| Course concept | Chapter 2.1 sensor selection criteria and failure modes. |

## H.3 One temperature outlier of -12.3 °C

| Field | Detail |
|---|---|
| Symptom | A single temperature sample at -12.3 °C in a 60.35 h record |
| When | During the field profile window |
| Diagnosis | DHT22 occasionally returns an invalid frame. The receiver range check (-40 to 80) accepts it, so it enters history. |
| Fix | Not yet applied. Options: a tighter classroom plausibility window, or cross-checking with the neighbouring sample before accepting. |
| Lesson | A valid range is not a valid value. Plausibility depends on the environment. |
| Course concept | Chapter 2.4 data quality; Chapter 3.3 validation. |

## H.4 Relay polarity mismatch on the real sample

| Field | Detail |
|---|---|
| Symptom | Fan behaved inverted compared with the local demo |
| When | First hardware test in Phòng 101 |
| Diagnosis | The repository default is `G11_RELAY_ACTIVE_HIGH 0` (active LOW). The installed relay module triggers on HIGH. |
| Fix | `G11_RELAY_ACTIVE_HIGH 1` in `wifi_config.h` on that sample. Documented in Appendix D. |
| Lesson | As-built documentation differs from the reference design. Handover must record the deviation. |
| Course concept | Chapter 2.1 wiring; Chapter 5.7.5 handover dossier. |

## H.5 Presence pin mismatch on the real sample

| Field | Detail |
|---|---|
| Symptom | No presence detected on the physical sample |
| When | First hardware test in Phòng 101 |
| Diagnosis | The radar output was wired to GPIO32 but the firmware default is GPIO33. |
| Fix | `G11_PRESENCE_PIN 32` in `wifi_config.h` on that sample. |
| Lesson | Pin tables must match the physical wiring, not the other way round. |
| Course concept | Chapter 5.3.1 part 4 (wiring diagram and pin table). |

## H.6 Local demo offline detection at 15.5294 s

| Field | Detail |
|---|---|
| Symptom | Offline label appears at 15.53 s in the local simulator, slightly above the 15 s target |
| When | Local demo timing measurement (`do-tre-demo-local.json`) |
| Diagnosis | The dashboard polls `/api/state` every 1 s, so the display can lag up to one poll interval behind the server decision. |
| Fix | Not applied. The hardware benchmark met the target at 14.973 s. A sub-second poll would burn requests for no benefit. |
| Lesson | A target that depends on a polling loop inherits the polling interval. Choose the loop rate to match the target. |
| Course concept | Chapter 3.2 polling versus event-driven design. |

## H.7 Missing sequence samples and capture gaps

| Field | Detail |
|---|---|
| Symptom | 1,713 of 35,189 expected sequence numbers absent (4.87 percent); 342 capture gaps over 15 s; 1,467 live receipt gaps over 15 s |
| When | During the field profile window |
| Diagnosis | Wi-Fi outages, router reboots and VPS restarts. The device buffers and replays, so the 10,651 backfilled samples recover most of the loss. |
| Fix | Buffering and replay, plus `sample_id` deduplication so the replay does not duplicate. |
| Lesson | At-least-once delivery plus a replay window is the practical answer to intermittent loss. |
| Course concept | Chapter 2.3 MQTT QoS; Chapter 3.3 buffering. |

## H.8 Broker outage replay on hardware (27 s)

| Field | Detail |
|---|---|
| Symptom | Broker stopped, device kept sampling, broker restarted, device replayed |
| When | 13 December 2026, during hardware testing (`evaluation/render_report.py` NFR5 evidence note, and the retired `evaluation/results/bao-cao-ket-qua.md` in git history) |
| Diagnosis | The outage was too short to empty the 1,024 sample buffer, but it replayed 4 samples and proved the replay path end to end. |
| Fix | Already designed; validated. |
| Lesson | A short outage is a cheap test. Test the replay path before the long outage. |
| Course concept | Chapter 2.3 QoS 1; Chapter 3.3 resilience. |

## H.9 Mosquitto WSS listener rollback on restart failure

| Field | Detail |
|---|---|
| Symptom | If the WSS listener could not start (for example a port conflict or a config typo), the whole broker failed |
| When | During deployment testing |
| Diagnosis | The `install.sh publish` step could leave the system without a working broker. |
| Fix | The script disables the listener (`esp32.conf.disabled`), restarts the broker safely, and stops before touching the HTTPS vhost. Documented in README and Appendix K. |
| Lesson | Automate rollback, not just install. |
| Course concept | Chapter 3.5 deployment and rollback. |

## H.10 Write-once provisioning avoids accidental secret rotation

| Field | Detail |
|---|---|
| Symptom | Re-running `install.sh stage` could regenerate passwords and break existing devices |
| When | During deployment testing |
| Diagnosis | Random secrets are convenient for a first install but dangerous when reused. |
| Fix | `write_once` in `provision.py` uses an atomic hardlink and refuses to overwrite an existing file. Rotation is a deliberate manual procedure. |
| Lesson | Idempotency must protect secrets, not just files. |
| Course concept | Chapter 4.4 key protection. |

# Appendix I: Trial operation log

The course asks for a seven-day continuous trial with three reliability
indicators. The team has not completed that trial. This appendix records what
was actually measured and what remains open, rather than presenting an
incomplete trial as finished.

## I.1 Status of the seven-day trial

| Course requirement | Status | Evidence |
|---|---|---|
| Seven-day continuous run, no intervention unless something fails | Not completed | Longest measured live window: 60.35 h (see I.2) with gaps |
| Operations log with four entries per day | Partially maintained | Capture and command statistics in `do-that-vps.json`; no per-day narrative log |
| Delivery rate | Computable for the measured window | See I.2 |
| Longest continuous run without intervention | Computable for the measured window | See I.2 |
| Manual interventions | Not tracked formally | See I.4 |

## I.2 Measured field window (60.35 h)

Source: `evaluation/results/do-that-vps.json`, `data_origin: measured`.

| Metric | Value |
|---|---|
| Window | 2026-12-12T18:01:13+07:00 to 2026-12-15T06:22:26+07:00 |
| Span | 60.35 h with gaps |
| Samples | 35,107 |
| Samples with all three measurements valid | 34,455 (98.14 percent) |
| Backfilled samples | 10,651 |
| Boots | 7 |
| Expected sequence numbers received | 33,476 of 35,189 (95.13 percent) |
| Capture gaps over 15 s | 342 |
| Live receipt gaps over 15 s | 1,467 |
| CO₂ statuses | warmup 454, ok 34,468, uart_error 185 |
| Presence detected | 35,106 of 35,107 |
| Capture to SQLite latency | median 1.356 s, P95 3.34 s |

Interpretation:

- The delivery rate for this window, measured as received sequence numbers
  divided by expected sequence numbers, is 95.13 percent. The receiver's
  `sample_id` deduplication means the stored row count matches the received
  count rather than the published count.
- The 1,467 live receipt gaps over 15 s do not all mean data loss: many are
  explained by the 10,651 backfilled samples that arrived later at their
  capture time.
- The 7 boots are Wi-Fi or power interruptions, not application restarts.
  The buffer and replay path handled them.
- This is not a seven-day trial. It is 60.35 h spread over 2.5 days with
  gaps, and it included deliberate test commands.

## I.3 Modelled 7-day storage load

Source: `evaluation/results/ket-qua-chay.json` (`storage` block),
`data_origin: local_storage_test_synthetic_input`.

| Metric | Value |
|---|---|
| Records | 120,960 |
| Step | 5 s |
| Window | 2026-02-02T00:00 to 2026-02-09T00:00 (+07:00) |
| Batch insert | 0.764 s |
| Chart points returned | 600 |
| History query times | 295.01, 291.89, 294.68, 291.29, 297.92 ms |
| Median | 294.68 ms |
| Database size | 34,041,856 bytes |

This answers a different question from the live trial: can the storage layer
hold and query a full week at the intended rate. It does not answer the
operational question of whether the device and network stay up for seven
days.

## I.4 Manual interventions

The team did not keep a formal intervention log. Interventions during the
measured window included: reflashing firmware to fix the presence pin and
relay polarity (H.4 and H.5), and running the benchmark scripts. These
appear in the fault log, not in a daily operations log. A future trial
should log every intervention with its timestamp.

## I.5 What a complete trial would need

1. A room with the device installed and untouched for seven days.
2. A cron job or script that records the delivery rate daily.
3. A log of every connectivity loss with its time and duration.
4. A log of every manual intervention.
5. A note of any abnormal behaviour.

# Appendix J: Security dossier

Each item from the Chapter 4 Section 4.5.5 checklist with status, reason and
evidence. "Done" requires evidence, not intention.

## J.1 All default passwords changed on every component

**Status: done**

- Devices use per-device MQTT credentials generated by `provision.py`.
- The Mosquitto broker uses generated password files, not the package
  default.
- The dashboard initial passwords come from `bootstrap.json`, written once
  with `umask 077` and readable only by root. The README instructs the owner
  to change them after first login.
- The local demo uses the published demo accounts from `README.md`
  (`quanly` / `quanly-demo`, `giangvien` / `giangvien-demo`); these are
  demo-only and never deployed.

Evidence: `deploy/ubuntu/provision.py`, `backend/access.py` (scrypt hashing,
12 to 256 character policy), README runbook.

## J.2 Each device has its own identity, no shared token or key

**Status: done**

- Each room maps to one `device_id` and one MQTT username. The ACL generated
  per device allows exactly three topics for that room.

```text
user esp32-room01-01
  topic write g11/room01/telemetry
  topic write g11/room01/ack
  topic read  g11/room01/command
```

Evidence: `deploy/ubuntu/provision.py`, `deploy/ubuntu/install.sh`.

## J.3 Encryption enabled on all data channels, no unencrypted public port

**Status: done with a documented exception**

- Public hop: TLS 1.2/1.3 at Nginx, Let's Encrypt certificate, renewal hook.
- Device hop: MQTT over WSS through Nginx `/mqtt`, so the device never sees a
  plain-text channel to the internet.
- Internal hop: MQTT over plain TCP on loopback. Loopback traffic never
  leaves the host, so the team accepted plain TCP for the internal hop.
- Backend HTTP: loopback only.
- Local LAN demo listener: anonymous and unencrypted by design, documented as
  trusted-LAN only.

Evidence: `deploy/ubuntu/nginx-https.conf`, `deploy/ubuntu/mqtt-local.conf`,
`deploy/ubuntu/mqtt-websocket.conf`, README.

## J.4 Devices verify the server certificate

**Status: done**

- The firmware sets `config.broker.verification.certificate` from
  `G11_MQTT_CA_CERT` (ISRG Root X1 PEM). There is no verification-disabling
  call in the source tree.
- The HTTPS clock fallback also uses the same CA bundle.

Evidence: `firmware/sensor_console/telemetry.h` (broker verification),
`firmware/sensor_console/clock_sync.h` (`esp_http_client` with
`cert_pem`). Grep for `skip_cert_common_name_check` or `esp_mqtt_client_...`
with disabled verification returns nothing in `firmware/`.

## J.5 No secrets left in source code or repository

**Status: done**

- `.gitignore` covers `data/`, `wifi_config.h`, `.env`, `*.log`.
- The repository contains `wifi_config.example.h` with placeholders only.
- Secrets on the VPS live in `bootstrap.json` (root 0600), `site.json`
  (root:iot-g11 0640), and Mosquitto passwd and ACL files (0400).
- The repository does not contain any password, token or private key. The
  demo accounts in `README.md` are published demo credentials, not secrets.

Evidence: `.gitignore`, `git grep` for password and secret patterns returns
only documentation and code that reads configuration.

## J.6 API has authentication and authorisation, cross-unit access denied

**Status: done**

- Every API endpoint except login, logout and static files requires a valid
  session cookie.
- A lecturer can only access rooms in their assigned list; a manager only
  rooms in their buildings. The server re-checks access on every request.
- The test `tests/test_permissions_and_room_isolation` exercises 401 for
  anonymous requests and 403 for cross-room access, including `config`
  (manager only) and timetable edits.

Evidence: `backend/server.py` (`selected_room`, `control`),
`backend/access.py` (`Sessions.account`, `save_lecturer`),
`tests/test_project.py::test_permissions_and_room_isolation`.

## J.7 All unneeded ports and network services closed

**Status: done with an operator task**

- Public ports: 80 and 443 only. The broker listeners and backend bind to
  loopback.
- The install script does not configure a firewall. The README instructs the
  operator to close everything except 80, 443 and the SSH management port
  using `ufw` or the provider security group.
- The demo listener is opt-in with `--esp32-lan` and is documented as
  trusted-LAN only.

Evidence: `deploy/ubuntu/nginx-https.conf`, `deploy/ubuntu/mqtt-local.conf`,
`deploy/ubuntu/mqtt-websocket.conf`, README Step 4.

## J.8 Remote firmware update with signature verification and rollback plan

**Status: not done**

- There is no OTA mechanism. Firmware is flashed by USB with the Arduino IDE.
- There is no signed image and no rollback plan.
- The impact is that a firmware update requires physical access and a bad
  flash requires a physical re-flash.

Reason: the course expects this item, but the team ran out of time before the
exam window. The remaining work is to integrate the ESP-IDF OTA API with a
signature check and to add a rollback partition.

## J.9 Asset inventory with location, firmware version, certificate dates

**Status: partially done**

- Room and device IDs exist in `site.json` and `bootstrap.json`.
- Firmware versions are not recorded centrally. The radar module records its
  own version in `data/esp32-room01-01/ld2420-truoc-chinh-20261216.json`
  (`firmware v1.6.1`).
- Certificate issue and expiry dates are not recorded in the repository;
  they live in the Let's Encrypt renewal config on the VPS.
- Location: Phòng 101 for the physical sample.

Reason: the team did not create an inventory file. The remaining work is a
small JSON or CSV with one row per device plus the certificate metadata, and
a script to refresh it.

## J.10 Access and admin actions logged, logs protected from deletion

**Status: not done**

- Nginx writes access and error logs, and journald keeps systemd logs for
  the two services. These are host-level logs.
- The backend does not record admin actions (account changes, threshold
  changes, timetable edits) in an application-level audit table.
- Logs are not immutable or write-once.

Reason: application-level audit logging was cut during implementation. The
remaining work is an `audit` table in `accounts.sqlite` plus a retention
policy, and writing the journal to a protected location.

## J.11 Data retention periods and a deletion mechanism on expiry

**Status: done**

- Retention is 7 days per room. The receiver deletes older rows on every
  insert.
- Sessions expire after 8 h and are cleaned on login.
- The presence table keeps 28 days for prediction and is pruned by slot.

Evidence: `backend/storage.py` (`RETENTION_HOURS`, retention delete),
`backend/access.py` (session expiry), `backend/planning.py`
(`HISTORY_DAYS`).

## J.12 Legal basis for data collection, consent mechanism and deletion path

**Status: not done**

- Occupancy data is personal data under the 2025 Vietnamese law on personal
  data protection. The system records presence per room in 30-minute slots
  and stores it for 28 days.
- There is no consent notice in the dashboard, no documented legal basis,
  and no path for a data subject to request deletion.

Reason: the team documented the gap rather than claiming compliance. The
remaining work is a short privacy notice in the dashboard, a documented
legal basis (legitimate interest of the building operator, or consent), and
a data subject request procedure.

## J.13 Summary table

| # | Item | Status | Evidence |
|---|---|---|---|
| 1 | Default passwords changed | Done | `provision.py`, `access.py` |
| 2 | Per-device identity | Done | `provision.py` ACLs |
| 3 | Encryption on all channels | Done, internal loopback TCP accepted | Nginx and Mosquitto configs |
| 4 | Devices verify server certificate | Done | `telemetry.h`, `clock_sync.h` |
| 5 | No secrets in repository | Done | `.gitignore`, `wifi_config.example.h` |
| 6 | API authentication and authorisation | Done | `server.py`, tests |
| 7 | Unneeded ports closed | Done, firewall is operator task | Nginx and Mosquitto configs, README |
| 8 | Remote update with signature and rollback | Not done | No OTA in the source tree |
| 9 | Asset inventory | Partially done | `bootstrap.json`, radar JSON |
| 10 | Access and admin logging | Not done | No audit table |
| 11 | Retention and deletion | Done | `storage.py`, `access.py`, `planning.py` |
| 12 | Legal basis and consent | Not done | No privacy notice |

# Appendix K: Handover dossier

The handover test is: another team must rebuild the system from this dossier
without asking a question. The dossier below is written for that reader.

## K.1 Instructions to rebuild the system

### K.1.1 Local demo (two commands)

Requirements: Python 3.10 or newer, `mosquitto`, `mosquitto_pub`,
`mosquitto_sub` on the PATH.

```sh
git clone <repository-url> iot-g11 && cd iot-g11
python3 run.py
```

Open `http://127.0.0.1:8080`. Sign in as `quanly` / `quanly-demo` (manager)
or `giangvien` / `giangvien-demo` (lecturer). Two simulated rooms run by
default. Ports: HTTP 8080, MQTT 18883. Optional flags:
`--web-port`, `--mqtt-port`, `--no-simulator`, `--site-config`,
`--broker-config`, `--esp32-lan <LAN-IP>`.

### K.1.2 Hardware room (ESP32)

1. Copy `firmware/sensor_console/wifi_config.example.h` to
   `firmware/sensor_console/wifi_config.h` (git ignored).
2. Fill in the Wi-Fi SSID and password, the MQTT URI, the MQTT username and
   password, and, if the URI is `wss://`, the CA certificate PEM.
3. Set `G11_ROOM_ID` and `G11_DEVICE_ID` to match the room in `site.json`.
4. Set `G11_PRESENCE_PIN` if the radar output is not on GPIO33, and
   `G11_RELAY_ACTIVE_HIGH 1` if the relay module triggers on HIGH.
5. Compile with the Arduino ESP32 core 4.0.0, board ESP32 Dev Module,
   library DHT sensor library (Adafruit). Flash by USB. Serial monitor at
   115200.
6. Run the backend with `--esp32-lan <laptop-LAN-IP> --no-simulator` on a
   trusted test LAN. The local listener is anonymous with a topic ACL, so
   never expose it to the internet.

### K.1.3 VPS (Ubuntu)

Prerequisites: root on an Ubuntu VPS, DNS A record for the domain pointing
at the VPS. The domain is fixed as `iot.handsomeinformaticsclub.xyz` in the
deploy scripts; change it consistently in `install.sh`, `provision.py` and
the Nginx templates before running.

```sh
sudo bash deploy/ubuntu/install.sh stage    # install everything, HTTP only, ACME webroot
sudo bash /opt/iot-g11/deploy/ubuntu/install.sh publish  # obtain the certificate, enable WSS, install HTTPS
```

Then configure the ESP32 per K.1.2 with `wss://<domain>/mqtt` and the
credentials from `/etc/iot-g11/bootstrap.json`. Verify:

```sh
systemctl status iot-g11 iot-g11-mqtt nginx
curl -I https://iot.handsomeinformaticsclub.xyz/
```

Only ports 80 and 443 (and 22 for administration) should be public. Close
everything else with `ufw` or the provider security group.

## K.2 Architecture and wiring diagrams

See Appendix C for the architecture and Appendix D for the wiring. Both
match what was installed. The wiring includes the two deviations from the
repository default (presence pin GPIO32, relay active HIGH).

## K.3 Asset inventory

| Asset | ID | Location | Firmware version | Installed | Notes |
|---|---|---|---|---|---|
| ESP32 + DHT22 + CO₂ + LD2420 | `esp32-room01-01` | Phòng 101 | TO FILL (sketch revision) | 2026-12 (exact date TO FILL) | Physical sample |
| Relay module (active HIGH, NO) | part of `esp32-room01-01` | Phòng 101 | n/a | same | Trigger level documented |
| VPS Ubuntu | iot.handsomeinformaticsclub.xyz | VPS provider | n/a | 2026-12 (TO FILL) | Nginx, Mosquitto, backend |
| Mosquitto broker | `iot-g11-mqtt.service` | VPS | n/a | same | Two listeners, loopback only |
| Backend | `iot-g11.service` | VPS | n/a | same | Loopback HTTP 18081 |
| Certificate | Let's Encrypt for the domain | VPS | n/a | see renewal config | Renewal hook reloads Nginx |

Certificate issue and expiry dates are visible with:

```sh
sudo certbot certificates
```

## K.4 Operator guide (non-programmer)

The operator does not need to write code. Daily and weekly tasks:

| Task | How | Frequency |
|---|---|---|
| Check the dashboard | Open the browser, sign in, look at the overview | Daily |
| Change a threshold | Open the room, edit the threshold card, save | As needed |
| Edit the timetable | Open the room, edit the timetable, save | As needed |
| Manage lecturer accounts | Open account management, create or disable | As needed |
| Restart the backend after a config change | `sudo systemctl restart iot-g11` | After editing `site.json` |
| Check logs | `journalctl -u iot-g11 -f`, `journalctl -u iot-g11-mqtt -f` | When something looks wrong |
| Back up the data | `sqlite3 /var/lib/iot-g11/room.sqlite ".backup /path/backup.sqlite"` (repeat for each room and accounts) | Weekly |
| Renew the certificate | Automatic via `certbot.timer` | Monthly check |
| Upgrade the code | Copy new source to the VPS, back up SQLite, run `install.sh stage` again | When a new version is ready |

## K.5 Troubleshooting guide

| Symptom | Possible cause | How to fix |
|---|---|---|
| Room shows offline on the dashboard | Device or network down; broker down; wrong credentials | Check `journalctl -u iot-g11-mqtt`; check the device serial output; ping the VPS |
| Fan does not turn on from the dashboard | Device offline; wrong mode; expired command | Check the online badge; switch to manual; resend |
| Command shows timeout | Device did not ACK within 5 s | Check the device serial output; check the clock is valid (`Waiting for NTP` means the clock is not ready) |
| Schedule commands rejected with `Waiting for NTP` | Device clock not synchronised | Wait for SNTP, or configure `G11_CLOCK_HTTPS_URL` and the CA |
| CO₂ shows null | Sensor warming up (180 s) or UART error | Wait 3 minutes after boot; check the UART wiring |
| Presence always CLEAR | Radar output not on the configured pin; radar not powered | Check the pin table in Appendix D; check the serial output |
| Fan behaves inverted | Relay polarity mismatch | Set `G11_RELAY_ACTIVE_HIGH` correctly |
| Dashboard returns 403 on every action | Origin header mismatch | Set `IOT_PUBLIC_ORIGIN` to the actual HTTPS origin |
| Login blocked after several attempts | Rate limit (15 failures in 60 s per IP and account, 10 requests/min at Nginx) | Wait one minute |
| Cannot reach the dashboard | Nginx down; certificate expired; port closed | `systemctl status nginx`, `sudo certbot certificates`, check the firewall |
| History shows gaps | Device was offline; retention deleted old rows | Check the online badge; retention is 7 days by design |

## K.6 Security dossier

See Appendix J. It is part of this dossier.

# Appendix L: Teamwork and peer assessment

## L.1 Role allocation

The team split work by architecture layer, following the Chapter 5.6.1
reference allocation. Each member owns a deliverable and must be able to
present it.

| Role | Scope | Deliverables |
|---|---|---|
| Device lead | Hardware, wiring, firmware, energy | BOM, pin table, firmware sources |
| Backend lead | Server, database, API, alert rules | Schema, endpoint list, tests |
| Interface lead | Dashboard, UX, demo | Screens, demo script, backup video |
| Deployment and security lead | VPS install, TLS, ACLs, audit | Install scripts, security dossier |

## L.2 Peer assessment

Peer assessment is not recorded in this repository. The table below is the
form to fill in. Each member should rate the others on contribution,
communication and reliability on a 1 to 5 scale, and the average feeds the
teamwork criterion in the rubric.

| Member | Contribution (1-5) | Communication (1-5) | Reliability (1-5) | Average | Comments |
|---|---|---|---|---|---|
| TO FILL | | | | | |
| TO FILL | | | | | |
| TO FILL | | | | | |
| TO FILL | | | | | |

## L.3 Git evidence

The repository history has four commits, all attributed to one author in this
working copy. The team should verify the actual per-member commits and
include the short hashes here.

| Commit | Date | Summary |
|---|---|---|
| `719dd6f` | 2026-11-12 | hello |
| `724d9cb` | 2026-12-18 | complete the system and update operations documentation |
| `ec60891` | 2026-12-18 | document architecture and IoT communication design |
| `8976ea0` | 2026-12-19 | new doc |

Evaluation evidence files record their own capture time and data origin,
which supports the contribution story: the benchmark scripts, simulation
model and field profile were all produced inside the team and are traceable.

## L.4 Risk register

See Chapter 8 section 8.4.

## L.5 Self-assessment against the rubric

The team should fill this in before submission. The weights are from the
course rubric.

| Criterion | Weight | Self-assessment | Evidence |
|---|---|---|---|
| Defining the problem | 10 percent | TO FILL | Chapter 1 |
| Analysis and system design | 25 percent | TO FILL | Chapters 2 and 3, Appendices A to F |
| Building the system | 35 percent | TO FILL | Chapter 4, Appendices D to G |
| Testing | 10 percent | TO FILL | Chapter 5, Appendix H |
| Report and presentation | 15 percent | TO FILL | This report |
| Teamwork | 5 percent | TO FILL | Appendix L |
