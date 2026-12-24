# Group 11 · IT4735E project report

This directory holds the written project report for the Group 11 classroom
environment monitoring and proactive ventilation system.

| File | Contents |
|---|---|
| [IoT_Group11_Report.md](IoT_Group11_Report.md) | The full report: main chapters 1 to 9 plus appendices A to L |
| [Classroom presence and ventilation](Occupancy_and_Ventilation.md) | Installed LD2420 and LED behavior, dual temperature profiles, timing and hardware test record |
| [From nine assignments to the IoT backend](Assignments_and_IoT_Backend.md) | Lab solutions, backend design, ThingsBoard trade-offs and a replay demonstration |
| [Slide outline](Slide_Outline.md) | 26 slides in six sections, 15 minutes including the demo, Vietnamese slide text, Mermaid diagrams and speaker notes |
| [Source excerpts](Slide_Code.md) | Vietnamese notes and source excerpts for slides 05–18 |
| [Short presentation](Slide_Outline_12min.md) | 15 slides in 12 minutes |
| [Architecture and code walkthrough](Group11_Defense.md) | Technical walkthrough with 14 sections, source excerpts, Mermaid diagrams, notes and a local demonstration |
| [Earlier capstone presentation](Group11_Capstone_Presentation.pptx) | 40 slides with speaker notes, including 27 defense slides and 13 technical reference slides |
| [Presentation PDF](Group11_Capstone_Presentation.pdf) | Widescreen projection copy |

## Current presentation

Start with [the slide outline](Slide_Outline.md) for the current control and scheduling logic. Use [the source excerpts](Slide_Code.md) for code. The [earlier walkthrough](Group11_Defense.md) still shows a retired history-based planner and a shared fan latch. Slides 13–14 supersede those examples.
Walkthrough sections 1–5 cover the device and network, 6–9 follow a class into the ESP32
schedule, and 10–14 trace replay, access control and command confirmation.
The report holds the measurements for questions. Appendix G includes
[screenshots of the local simulator](screens/).

## Earlier presentation guide

The existing PowerPoint and PDF predate the dashboard changes.

| Slides | Subject | Report coverage |
|---|---|---|
| 1–6 | Problem, users, requirements, architecture choices and room hardware | Chapters 1–3, Appendices A–D |
| 7–13 | Telemetry, offline replay, database indexes, commands, prediction, schedule synchronization and the dashboard | Chapters 3–4, Appendices C, E–G |
| 14–15 | Ubuntu provisioning, TLS publication, internal routes and service ownership | Chapters 3–4, Appendix K |
| 16–23 | Tests, hardware timing, field profile, continuous run, replay, modeled ventilation and fault diagnosis | Chapters 5–6, Appendices H–I |
| 24–27 | Operating cost, team deliverables, roadmap and conclusion | Chapters 6–8, Appendices B, J–L |
| 28–40 | Requirements, as-built wiring, worked SQL example, API access, demo, trial, security, handover, cost sensitivity, teamwork and references | Chapter 9 and Appendices A–L |

Slide 13 shows the local simulator dashboard. Slide 19 charts measured hourly CO₂. Slide 22 compares simulated control policies.

Sources of truth used while writing:

- `README.md` at the repository root describes the system as built.
- `evaluation/results/` holds the measured, simulated and modeled datasets cited
  in the report. Each table in the report names the file it came from.
- `AGENTS.md` documents the course-aligned report plan and the known gaps the
  report must state honestly.

Rendering: the report is plain Markdown with Mermaid diagrams. Any Markdown
viewer that supports Mermaid renders the diagrams; the tables and text render
everywhere.
