# EmergencyPrep

> **A standalone, drop-in 3-ring Household Emergency Preparedness Skill Tree for [LifeCurriculum](https://github.com/mile357/lifeCurriculum)** (`tree_id: "emergency-prep"`).

EmergencyPrep is a calm, practical, criterion-referenced roadmap for **late teens and adults** who are part of a household that may include children — preparing families to weather a **1–2 week interruption in essential services** (power, water, sewer, internet/cell, supply chain, and information) safely, healthfully, and with steady morale, and to connect cleanly with community mutual aid and official relief if a disruption lasts longer.

- **Calm & Civic (Not Doomsday / Not Tactical)**: Synthesizes Oregon OEM / Washington EMD *Be 2 Weeks Ready* (14-day spine + **2×4 Method**), FEMA *Ready.gov* / EFFAK, CDC & EPA emergency water/sanitation/air standards, USDA blackout food safety, *Map Your Neighborhood*, and NCTSN / American Red Cross *Psychological First Aid*. Zero weapons; zero wilderness hunting/trapping/foraging; zero fear-mongering.
- **Dual-Climate & Dual-Housing Parity**: Location-agnostic US baseline with dedicated skills for **both extreme cold and extreme heat**, plus explicit **apartment/renter-safe pathways** alongside homeowner tracks across utilities, water, off-grid cooking, thermal sheltering, backup power, and commuting.
- **Peacetime `3.0` Observability**: Every target mastery (`3.0`) is genuinely verifiable in peacetime without waiting for a real disaster — using **hands-off physical walkthroughs** (locate the real shutoff + exact tool without cutting live service), **measurable peacetime dry runs** (thermometer confirmation for heat/cold sheltering, zero-grid meal prep, dry-staged twin-bucket setup), and **printed 1-page offline reference cards** that work when power and internet are down.
- **100% LifeCurriculum Native**: Ships with Schema v2 Level-2.0 placement checks (`critical_safety: true` on lethal-hazard items), Marzano `2.0`/`3.0`/`4.0` scales, live-verified `https://` guides & check-digit-valid ISBN-13 books, custom monochrome `24×24` SVG domain emblems, and strict `pack_id`-isolated T-shaped progression that co-installs cleanly alongside `life-curriculum` with zero collisions or cross-tree bleed. *(Pairs optionally with `life-curriculum`'s `first-aid-response` for acute CPR/trauma and `outdoors-wilderness` for backcountry skills.)*

---

## 3-Ring Skill Tree Map (`2 · 3 · 2` = 7 Domains · 40 Skills)

| Ring | Pack | Focus | Domains | Skills | Unlock Path |
| :--- | :--- | :--- | :--- | :---: | :--- |
| **Ring 1** | [`packs/ep-ring-1`](packs/ep-ring-1) | **72-HOUR BASELINE** — Plans, Alerts, Shutoffs & Outage Safety | `family-plan-comms`, `home-outage-baseline` | 12 *(6 `$0` Day-1 roots)* | Open Day 1 |
| **Ring 2** | [`packs/ep-ring-2`](packs/ep-ring-2) | **2-WEEK HOUSEHOLD SYSTEMS** — Water, Sanitation, Food, Heat/Cold & Power | `water-sanitation`, `food-offgrid-cooking`, `thermal-shelter-power` | 17 *(1 bounded 14-day habit)* | 1-hop `2.0` entry from Ring 1 |
| **Ring 3** | [`packs/ep-ring-3`](packs/ep-ring-3) | **EXTENDED RESILIENCE & MUTUAL AID** — Meds, PFA, Kids, Neighbors & Relief | `medical-family-resilience`, `community-mutual-aid` | 11 *(Capstone dry run)* | Checkpoint A (`ep-ring-1` 2@2.0/domain) + anchor |

See [`docs/BLUEPRINT.md`](docs/BLUEPRINT.md) for the complete 40-skill map and dependency graph, and [`docs/CONTRACTS.md`](docs/CONTRACTS.md) for pack schema and quality invariants.

---

## Installing in LifeCurriculum

### Option 1 — GitHub Pack Sync (Recommended)
1. Open your **LifeCurriculum** app and sign in as an **Admin**.
2. Go to **Admin → Curriculum & Packs → Install from GitHub**.
3. Enter the repository URL:
   ```text
   https://github.com/mile357/EmergencyPrep
   ```
4. Select all three packs (`ep-ring-1`, `ep-ring-2`, `ep-ring-3`) — or start with `ep-ring-1` and add later rings as you progress — then click **Install**.
5. Switch to **Emergency Preparedness** via the tree switcher (`+ Tree` / `Manage Trees`). Your existing `Life Curriculum` progress and Ring 1 breadth milestones remain completely isolated.

### Option 2 — Manual Local Copy
Copy the pack directories from `packs/` into your LifeCurriculum instance's `packs/` directory:

```bash
cp -R packs/ep-ring-* /path/to/lifeCurriculum/packs/
```

LifeCurriculum auto-discovers the packs on the next catalog load with zero server changes required.

---

## Local Validation

`scripts/validate_ep.py` is a zero-dependency Python 3.9+ CLI validator that runs LifeCurriculum's strict Schema v2 + DAG validation (`lc_engine.packs.load_catalog`, `lc_engine.graph.validate_catalog(..., strict_v2=True)`, `lc_engine.icons.parse_svg_icon_file`), standalone + combined + co-install collision/bleed tests, and all editorial quality gates (ISBN-13 check digits, quiz option-length bias, `critical_safety` coverage, banned fear/compliance phrases, whole-number unlock thresholds, and `age_band` rules):

```bash
# Validate all EmergencyPrep packs (standalone, combined, and co-install check)
python3 scripts/validate_ep.py

# Validate a single ring pack during authoring
python3 scripts/validate_ep.py --ring 1

# Point explicitly to a local LifeCurriculum checkout (and fail if unavailable)
python3 scripts/validate_ep.py --life-curriculum-dir /path/to/lifeCurriculum --require-lc-engine
```

---

## Disclaimer

EmergencyPrep provides general household emergency-preparedness education grounded in public US civil-preparedness guidance. Nothing in these proficiency scales, placement checks, or curated resources constitutes individualized medical, clinical, legal, electrical, or structural engineering advice; consult qualified professionals and follow official local emergency orders during real incidents.
