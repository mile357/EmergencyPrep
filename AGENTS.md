# AGENTS.md — EmergencyPrep

> **Global Operating System**: This project follows **[SoftwarePrinter](https://github.com/mile357/SoftwarePrinter)** (boot from `PRINTER.md` only; load portable `skills/*/SKILL.md` and `core/*.md` / `playbooks/*.md` on demand when triggered).
>
> This file contains **only project-specific rules, paths, and verification gates** that extend or specialize SoftwarePrinter for the **EmergencyPrep** standalone drop-in skill tree for **[LifeCurriculum](https://github.com/mile357/lifeCurriculum)**.

---

## 1. Project Overview & Target Audience

- **Purpose**: A standalone, drop-in 3-ring household emergency preparedness skill tree (`tree_id: "emergency-prep"`) for LifeCurriculum preparing households to weather a **1–2 week interruption in essential services** (power, water, sewer, internet/cell, supply chain, and information) calmly, safely, and healthfully — and interconnect with community mutual aid and official relief if a disruption extends beyond two weeks.
- **Explicit Non-Goals**: **Not** a doomsday or tactical "prepper" manual; **no weapons**; **no hunting, trapping, or wilderness foraging** (those belong in a wilderness survival pack); **no duplication** of acute trauma/CPR (`lifeCurriculum`'s `first-aid-response`); and **not** a guide to founding a mutual-aid organization from scratch. Not individualized medical, legal, or engineering advice.
- **Target Form Factor(s)**: Pure JSON + monochrome `24×24` SVG content packs auto-discovered by LifeCurriculum (Desktop, Tablet, Wall Touchscreen, and printable Marzano 0–4 worksheets) via GitHub Pack Sync (`https://github.com/mile357/EmergencyPrep`).
- **Primary Audience**: **Late teens and adults** who are members of a household that may include children — location-agnostic US baseline with explicit contingencies for **both extreme heat and extreme cold**, plus **homeowner and apartment/renter parity**.

---

## 2. Project-Specific Sources of Truth

- **Architecture & Schema Contracts**: `docs/CONTRACTS.md`
- **Approved 3-Ring Domain & Skill Blueprint**: `docs/BLUEPRINT.md`
- **Automated Validator**: `scripts/validate_ep.py` *(zero-dependency Python 3.9+ validator)*
- **Drop-In Curriculum Packs**:
  - `packs/ep-ring-1/` — Ring 1 · 72-HOUR BASELINE (2 domains, 12 skills, 6 Day-1 `$0`-purchase Type-A roots)
  - `packs/ep-ring-2/` — Ring 2 · 2-WEEK HOUSEHOLD SYSTEMS (3 domains, 17 skills)
  - `packs/ep-ring-3/` — Ring 3 · EXTENDED RESILIENCE & MUTUAL AID (2 domains, 11 skills)

---

## 3. Project-Specific Verification Gate

Before finishing any change to `packs/` or validation scripts, run:

```bash
# Validate a single ring standalone + quality gates + SVGs
python3 scripts/validate_ep.py --ring 1

# Validate all rings (standalone, combined DAG, quality gates, SVGs, and co-install alongside lifeCurriculum)
python3 scripts/validate_ep.py

# Explicitly point at a local checkout of lifeCurriculum for live lc_engine + co-install verification
python3 scripts/validate_ep.py --life-curriculum-dir /path/to/lifeCurriculum --require-lc-engine
```

Every change MUST pass with **0 errors and 0 warnings**:
- Strict LifeCurriculum Schema v2 validation (`validate_catalog(..., strict_v2=True)`) and acyclic unlock DAG.
- Standalone ring validation (every cross-pack unlock rule has `"soft": true`), combined 3-ring validation, and co-install validation alongside `lifeCurriculum/packs` with zero `domain_id`/`skill_id` collisions and zero cross-tree `ring_breadth` bleed.
- Explicit `"pack_id"` (`"ep-ring-1"` or `"ep-ring-2"`) + `"soft": true` on every cross-pack `ring_breadth` rule.
- Whole-number `min_level` thresholds (`2.0` or `3.0`) only — zero fractional unlock thresholds.
- Explicit `"skill_type"` (`"capability"` or `"habit"`) on every skill; **0 habits on Ring 1 Day-1 roots**; only **1 Type-B bounded 14-day habit experiment** across the 40-skill tree (`food-offgrid-cooking.fifo-pantry-rotation`).
- Scale label invariants: `scale["2.0"].label == "Foundational Knowledge"` (purely declarative) and `"complete at least one"` in `scale["4.0"].label` (including both solo-household and horizontal peer-mentoring pathways).
- Peacetime `3.0` Observability Standard: every `3.0` requires concrete physical assembly, a measurable peacetime dry run (e.g., thermometer check), a printed offline artifact, or a hands-off physical walkthrough locating the real fixture + tool (never pure verbal Q&A).
- Zero banned anti-pattern phrases (Gordon/neurodiversity compliance phrases AND fear/doomsday/tactical terms: `doomsday`, `shtf`, `looters`, `bug out`, `societal/civilization collapse`, `survivalist`, `weapons`, `firearms`, `without prompting`, `without reminders`, `without arguing`, `without sulking`, forced `eye contact`).
- 100% Quiz v2 coverage (`schema_version: 2`, `max_level: 2.0`, every skill and every `2.0` `criterion_index` covered, 3–4 items/skill, 4 if 4 bullets at `2.0`, 3–4 non-unsure options + 1 `is_unsure: true`, `"critical_safety": true` on life-safety hazards, zero severe option-length bias).
- Live-verified resources (`>= 1` per skill, `age_band` strictly `"all-ages"` or `"12-18"`, valid `https://` URLs, check-digit-valid ISBN-13 on every `type: "book"`).
- Sanitized monochrome `24×24` SVG icons in `icons/*.svg` passing `lc_engine.icons.parse_svg_icon_file`.

---

## 4. Project-Specific Constraints & Review Panels

- **Primary Review Panel**: Full 4-Seat Content & Curriculum Design Review Panel (Robert Marzano, Dr. Thomas Gordon, Adult Learning & Cognitive Ergonomics Specialist, BJ Fogg) + Emergency Preparedness SME.
- **Zero Core Edits**: Never require changes to LifeCurriculum core code; operate strictly within LifeCurriculum's drop-in pack, icon, and multi-tree contracts.
- **Zero Hallucinated Resources**: Every book ISBN-13 and `https://` URL must be live-verified before authoring.
- **Calm, Civic & Accessible Framing**: Horizontal household co-leadership (Method III agreements), renter/apartment parity, `$0` Day-1 launchpad, and printed offline reference cards that work when power and internet are down.
