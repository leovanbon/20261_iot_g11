# Agent Guide — IT4735E IoT Capstone Report

This file tells future agents how to work on this repository and its capstone report. Read it before editing report text, course-alignment material, or code evidence.

## Context

- **Course:** IT4735E — IoT and Applications (HUST, SoICT). Course slides in English are at:
  `/home/bon/20261/IT4735-IoT-va-Ung-dung/English/`
- **Project:** Group 11 classroom environment monitoring and proactive ventilation system.
  - ESP32 measures temperature/humidity (DHT22), CO₂ (MH-Z19/C8 over UART), and presence (LD2420).
  - Firmware controls the fan relay and alarm LED locally, stores thresholds/schedule in NVS, buffers telemetry offline.
  - Backend receives MQTT telemetry/ACKs, stores per-room SQLite, schedules timetable-based fan windows, serves REST API.
  - Dashboard provides live monitoring, history, controls, timetable/fan schedule, lecturer account management.
  - VPS deployment uses Nginx TLS/WSS, Mosquitto auth/ACL, systemd, and install/provision scripts.
- **Report language:** English (course materials used for planning are English).
- **Repo root:** `/home/bon/20261/IT4735-IoT-va-Ung-dung/IoT_checkpoint1/20261_iot_g11`
- **Authoritative repo overview:** the root `README.md` is the full English
  project report (moved there from `report/IoT_Group11_Report.md` on
  25 December 2026). `docs/Runbook_vi.md` is the Vietnamese operational
  runbook (the former root README). Keep both consistent with code if
  implementation changes.
- **Course requirements source:** Chapter 5 slides (especially §5.2 ten-step process, §5.3.1 eight dossier parts, §5.4.1 marking rubric, §5.5 report structure, §5.7.5 handover dossier, §5.2.10 trial operation) and Chapter 4 §4.5.5 security checklist.

## Project facts agents must use accurately

- **Local demo:** `python3 run.py` — two simulated rooms (`room01`, `room02`), HTTP `8080`, MQTT `18883` (configurable via `--web-port`/`--mqtt-port`). Demo accounts: `quanly` / `quanly-demo`, `giangvien` / `giangvien-demo`.
- **Hardware demo LAN:** `python3 run.py --esp32-lan <laptop-LAN-IP> --no-simulator`; listener is anonymous with topic ACLs — trusted test LAN only.
- **MQTT topics:** `g11/<room>/telemetry`, `g11/<room>/command`, `g11/<room>/ack`, QoS 1, no retain on VPS.
- **Protocol design:** MQTT over WSS between ESP32 and VPS via Nginx `/mqtt`; backend uses authenticated MQTT over TCP on loopback; dashboard uses HTTPS REST/JSON; ESP32 syncs time via SNTP with HTTPS `Date` header fallback.
- **Control:** hysteresis thresholds (`temp_on`/`temp_off`, `co2_on`/`co2_off`), local auto/manual mode, schedule windows (max 32), command expiry 5 s with target check and ACK.
- **Planning:** timetable only for the next 24 h, with 5/10/15 minute leads using occupied limits. The 28-day historical planner is retired and retained only as a synthetic evaluation baseline.
- **Storage:** SQLite per room (`room.sqlite`, `room-<id>.sqlite`), `accounts.sqlite`; 7-day retention; history capped at 600 points; `sample_id` deduplication; buffered samples stored at observed capture time.
- **Security implemented:** per-device MQTT credentials and ACLs, separate backend credentials, scrypt password hashes, SQLite sessions (8 h), secure cookies on VPS, origin check on mutations, login rate limits, receiver validation, role/room authorization, 5 s command expiry, retention deletion.
- **Known gaps (be honest in report):** controlled OTA rollback drill pending; full mTLS not implemented; multi-backend/HA not supported; calibrations/7-day live trial may need completion depending on evidence date; some admin-action audit logging/immutable logs may need strengthening.
- **Evaluation evidence:** `evaluation/` scripts and `evaluation/results/` recorded datasets/plots. Known final benchmark figures from project records: 20/20 telemetry displays within 10 s (max ~2.262 s), 10/10 fan command ACKs shown within 5 s (max ~2.396 s), offline detection ~14.973 s, SQLite 7-day load 120,960 records, broker outage 27 s replay on hardware, 10-minute offline modeled. Re-verify before citing if files changed.

## Course-aligned report plan

Follow Chapter 5 §5.5 ten-part structure and include the eight mandatory technical dossier parts, fault log, trial operation log, security checklist, and handover dossier.

### Main report structure

1. **Front matter** — cover, team info, abstract, TOC, lists of figures/tables, abbreviations, contribution summary link.
2. **Introduction** — real problem, user groups (building manager, lecturer), objectives, scope, quantified expected benefit. Link to Ch1 concepts (IoT = object + connectivity + data; collect–transfer–analyze–act; CapEx/OpEx/TCO thinking).
3. **Requirements analysis** — functional requirements table (`FR…`) and measurable non-functional requirements table (`NFR1…NFR5`) with verification method; use cases; constraints. Lesson: requirements must be testable.
4. **System design** — four-layer architecture diagram naming standard/protocol on every hop; hardware selection + BOM + pin table; protocol/platform rationale with rejected alternatives; edge-vs-cloud rationale; SQLite schema/index/query mapping; API endpoint table; security design; deployment design summary.
5. **Implementation** — firmware, backend, dashboard, deployment; representative code/screenshots; sequence diagrams for telemetry, command/ACK, schedule sync; reference fault log. Explain decisions, not just steps.
6. **Testing and results** — three-level test plan (unit, integration, adverse/stability); NFR result table; hardware benchmarks; simulation comparison; adverse scenarios; trial operations log and reliability indicators. Include what failed and how it was diagnosed.
7. **Evaluation** — objectives vs achieved table; strengths; limitations; cost/TCO + sensitivity analysis with ≥2 scenarios; security audit against OWASP IoT Top 10, ETSI EN 303 645, NIST IR 8259A, and Vietnam privacy/legal context; lessons learned.
8. **Conclusion and future work** — summary, individual/team learning statements, roadmap (OTA recovery testing, mTLS, CI, long trial, scaling, calibration/enclosure, mobile UI).
9. **Teamwork and project management** — roles by architecture layer, git workflow/work log, meetings, risk register, peer assessment; each member can defend any part.
10. **References** — course slides, RFCs/specs, NIST/ASHRAE/OWASP/ETSI, library docs.

### Mandatory appendices

- A — Full FR/NFR tables with verification methods.
- B — Bill of Materials (component, decisive spec, qty, unit price, source, reason for choice).
- C — Architecture diagram (four layers, protocols, built vs reused).
- D — Wiring diagram and pin-connection table (DHT22 GPIO27, CO₂ UART RX16/TX17, LD2420 OT2 GPIO32 on real sample / GPIO33 default, relay GPIO26 active-high on H-jumper sample / active-low default, LED GPIO25, photos).
- E — Database schema, keys, indexes, mapping index → query.
- F — API endpoint list (method, path, params, status codes, permissions) + Postman/executable HTTP test collection.
- G — UI screenshots with captions + demo script + backup video plan.
- H — **Fault log and lessons learned** (fault → symptoms → cause → fix → lesson → course concept). High-value section; use real recorded faults (`data/`, evaluation logs, git history) and label anything reconstructed.
- I — **Trial operation log** for 7-day continuous run and three reliability indicators: delivery rate, longest continuous run without intervention, number of manual interventions.
- J — **Security dossier**: 12-item Ch4 §4.5.5 checklist, each item done / not done / not applicable with reason and evidence.
- K — **Handover dossier** (§5.7.5): one-command rebuild, updated diagrams, asset inventory, non-programmer operator guide, troubleshooting table, security dossier.
- L — Teamwork and peer assessment.

### “What we learned” integration

Every major chapter should include a course-concept → project decision → evidence → lesson reflection. Use concrete project lessons:

- **Ch1:** justify the problem/benefit and architecture before choosing parts; self-hosted VPS vs cloud trade-offs.
- **Ch2.1:** sensor selection criteria; radar gate/hold tuning; CO₂ warm-up/errors; mains power assumption.
- **Ch2.2–2.3:** hybrid architecture; MQTT QoS 1 is at-least-once → `sample_id` deduplication; PUBACK ≠ application ACK; MQTT over WSS; HTTP REST for dashboard; alternatives CoAP/AMQP/HTTP polling rejected with reasons.
- **Ch2.4:** UTC epoch storage, indexed time-series queries, 7-day retention, 600-point cap, gap-preserving presence history, buffered sample timestamps.
- **Ch2.5:** edge local control survives outage; battery operation would require redesign.
- **Ch3.1–3.3:** ESP32 non-blocking loop/FreeRTOS queues, reconnect/NVS/buffer, TLS requires valid clock, secrets out of git; backend validation/authz/session/scrypt; implementation stack is Python+SQLite (correct earlier slide mismatch).
- **Ch3.4:** edge computing rationale; self-hosted deployment avoids lock-in but transfers ops/security work to team.
- **Ch3.5:** systemd/Nginx/Mosquitto deployment, cert renewal, rollback, one-command local demo; reproducible tests and benchmarks as evidence; add Docker Compose or explicitly justify systemd install script.
- **Ch4:** lifecycle security, per-device identity/ACL, TLS with CA verification, authz isolation, command expiry, retention/privacy; document the signed OTA path, rollback test gap, missing mTLS and audit logging gaps.
- **Ch5:** requirements must be measurable; fault log shows real engineering; handover test = another team rebuilds without questions; 7-day trial separates demonstrable from usable.

## Pre-submission gaps to close (check before finalizing report)

1. Run/complete 7-day trial operation and log delivery rate, longest continuous run, manual interventions.
2. Prove ≥24 h continuous hardware run if not already evidenced.
3. Document four adverse scenarios reproducibly: network loss mid-run, server stop/restart, malformed data, load spike.
4. Provide Postman collection or executable API tests for every endpoint.
5. Satisfy one-command rebuild expectation: done on 25 December 2026 with `deploy/ubuntu/bootstrap.sh`, a wrapper that chains `install.sh stage` and `publish`, degrades safely to the staged HTTP-only state when `publish` fails, and is documented in README and Appendix K.1.3. Remaining: demonstrate a full rebuild on the VPS once before submission.
6. Complete 12-item security dossier with evidence; address/mark gaps: controlled OTA rollback test, asset inventory/firmware version/cert dates, admin audit logs, legal/privacy basis for occupancy data.
7. Update wiring/pin tables/diagrams to actual installed hardware.
8. Verify no secrets in repo or git history (`wifi_config.h`, `data/`, bootstrap credentials are ignored/private; never quote secrets in docs or commits).
9. Prepare demo script, fallback local demo, and backup video.
10. Self-assess against §5.4.1 rubric; collect peer assessment and contribution/git evidence.

## Working rules for agents

- Treat `README.md` and code as source of truth; if you change behavior, update docs and tests.
- Preserve provenance: distinguish measured hardware data, simulated/synthetic data, and modeled results; never present simulations as live measurements.
- Cite concrete evidence (file paths, commands, result JSON/CSV) instead of vague claims.
- Explain *why* a decision was made and what alternative was rejected; this is explicitly graded.
- Do not fabricate test results, trial logs, fault history, or security compliance. Mark unverified items as gaps/TODO.
- Never commit `firmware/sensor_console/wifi_config.h`, `data/`, bootstrap/secrets, or credentials; do not include secret values in report text.
- Keep report aligned with the course marking weights: defining problem 10%, analysis/design 25%, building system 35%, testing 10%, report/presentation 15%, teamwork 5%.
- If adding report files, place them under a dedicated report directory and keep this guide updated with major scope changes.

## Report status (21 December 2026)

- The root `README.md` holds the full course-aligned report: front
  matter, chapters 1 to 9, and appendices A to L, written from the evidence in
  `evaluation/results/`. `report/README.md` indexes the defense materials
  (slide outline, code map, ERD, wiring, guides); `docs/Runbook_vi.md` is the
  Vietnamese runbook.
- Placeholders that the group must fill before submission: peer-assessment
  averages (front matter, L.2), per-member work-log rows (8.2), individual
  learning statement personalisation (7.2), rubric self-assessment
  (L.5), hardware photos (D), firmware version and install dates in the asset
  inventory (K.3), and cost verification (6.4, B). The roster is filled:
  Bùi Tiến Dũng 202416167 (device), Nguyễn Thị Hải Linh 202416263 (backend
  and interface), Nguyễn Gia Khánh 202416803 (deployment, operations and
  security; owns the VPS).
- Appendix I.2 records a 60.35 h field profile with gaps and a separate
  45 h 12 min 55 s single-boot live delivery interval measured on 21 December.
  Repeat the latter check with `evaluation/live_receipt_run.sql`.
- The report states the known gaps honestly: no 7-day continuous live trial
  or formal intervention log, 10-minute offline case is modelled, controlled OTA rollback testing pending, no mTLS, no admin audit log, no privacy/legal basis statement.
- Section 3.7 is a full security design: threat model and trust boundaries
  (3.7.1), controls by layer (3.7.2), defense in depth pairs (3.7.3), input
  validation surface (3.7.4), secrets handling (3.7.5) and residual gaps
  (3.7.6). Keep it in sync with Appendix J when controls change.
- Authored prose avoids the em dash character; tables use ASCII dashes.
- When adding new benchmark or trial evidence, update the affected tables in
  the report (5.3, 5.4, 5.5, I.2) and keep `data_origin` labels intact.


## Defense and dashboard update (24 December 2026)

- `report/Occupancy_and_Ventilation.md` documents the LD2420 input (GPIO32 on the installed node), GPIO23 occupancy LED and three-second hold. The firmware selects occupied or vacant temperature limits with a separate 120 s default vacancy timer. CO₂ demand remains independent. Field tuning is pending.
- `report/Assignments_and_IoT_Backend.md` relates the nine lab solutions to the implementation and documents the ThingsBoard alternative.
- Use [the 28-slide outline](report/Slide_Outline.md) for the six-part, 15-minute defense. Slide text and notes are Vietnamese, diagram labels are English. Keep the written report in English. Match [source excerpts](report/Slide_Code.md) to slides 05–19. Slide 10 explains IoT storage. Keep the [full ERD](report/Database_Schema.mmd) in Appendix E and backup C. The separate 12-minute outline and the old review map were removed on 25 December 2026; the walkthrough under report/archive predates timetable-only planning and independent demand flags and is reference only.
- Appendix G contains local simulator screenshots captured by `evaluation/check_dashboard.py`. Keep their provenance distinct from hardware measurements.
- Dashboard navigation separates live control, history, schedules and manager settings. The UI can restore existing schedule exceptions. Customization and cancellation remain in the manager API.
- NFR2a times application ACK display. NFR2b checks subsequent telemetry separately.

## Signed firmware releases (25 December 2026)

- Room 101 uses the ESP32 default dual-slot partition layout. See `firmware/ota.py`, `firmware/sensor_console/ota.h`, `backend/firmware.py`, README and Appendix J.8. The first USB bootstrap installed release 1. Releases 3 and 4 completed signed OTA trials on hardware. See `evaluation/results/ota-20261225.json`.
- Keep the signing key, token, generated `ota_config.h`, binaries, packages and build directories private. Use a higher release number after each attempt, including rollback. Check live `firmware_version` and `ota_trial`, then `wifi_profile` from release 4 onward. A successful HTTP response alone does not confirm installation.
