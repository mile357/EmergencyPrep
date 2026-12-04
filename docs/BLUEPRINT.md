# EmergencyPrep — Architecture & Domain Blueprint

> **Standalone LifeCurriculum Skill Tree** (`tree_id: "emergency-prep"`)
> **Target Audience**: Late teens and adults who are members of a household that may include children — homeowners and apartment renters alike.
> **North Star**: Weathering a **1–2 week interruption in essential services** (power, water, sewer, internet/cell, supply chain, and information) calmly, safely, healthfully, and with steady morale — and interconnecting cleanly with community mutual aid and official relief if a disruption lasts longer.
> **Explicit Non-Goals**: Not a doomsday or tactical "prepper" manual; zero weapons; zero hunting, trapping, or wilderness foraging; no duplication of acute clinical CPR/trauma (`life-curriculum`'s `first-aid-response`); and no expectation that a household build a mutual-aid organization from scratch.

---

## 1. Standards Backbone (Synthesized, Not Reinvented)

| Public Standard / Framework | Role in EmergencyPrep |
| :--- | :--- |
| **Oregon OEM / Washington EMD *Be 2 Weeks Ready*** | Primary 14-day structural backbone + the incremental **2×4 Method** (*2 Minutes → 2 Hours → 2 Days → 2 Weeks*) that eliminates overwhelm. |
| **FEMA *Ready.gov* / *Are You Ready?* & EFFAK** | National US all-hazards baseline, Emergency Financial First Aid Kit (EFFAK), 20-ft CO/generator clearance, extreme heat & winter-storm shelter rules, and 211/EOC/FEMA relief navigation. |
| **CDC / EPA Emergency Water & Sanitation + USDA FoodSafety.gov** | Authoritative life-safety thresholds: 1–2 gal/person/day water math, rolling boil & unscented bleach disinfection ratios, twin-bucket human-waste separation, and USDA 4-hr fridge / 48-hr freezer rules. |
| **FEMA *CERT Basic* (Unit 1 & Disaster Psychology) + *Map Your Neighborhood* (MYN)** | Calm home hazard securing, utility shutoff safety, neighbor check-in & `OK`/`HELP` window signage, and plugging into existing community relief. |
| **NCTSN / American Red Cross *Psychological First Aid (PFA)*** | *Look–Listen–Link* mental stabilization, honest age-appropriate reassurance for kids, predictable outage routines, and caregiver fatigue pacing. |

---

## 2. Packaging & Design Highlights

```text
EmergencyPrep/
├── AGENTS.md                   # Lean project rules pointing to SoftwarePrinter & LifeCurriculum gates
├── README.md                   # Install instructions, 3-ring map, validation commands
├── docs/
│   ├── BLUEPRINT.md            # Approved 3-ring domain & skill blueprint (this file)
│   └── CONTRACTS.md            # Pack schema invariants, peacetime 3.0 standard, DAG & quiz contracts
├── scripts/
│   └── validate_ep.py          # Zero-dependency validator invoking LifeCurriculum strict gates
└── packs/
    ├── ep-ring-1/              # RING 1 · 72-HOUR BASELINE (2 domains · 12 skills · 6 Day-1 $0 roots)
    ├── ep-ring-2/              # RING 2 · 2-WEEK HOUSEHOLD SYSTEMS (3 domains · 17 skills)
    └── ep-ring-3/              # RING 3 · EXTENDED RESILIENCE & MUTUAL AID (2 domains · 11 skills)
```

| Design Pillar | Binding Standard |
| :--- | :--- |
| **`2 · 3 · 2` Balanced 3-Ring Symmetry** | **7 domains · 40 atomic skills** — compact enough to stay practical and approachable, with clean Frontier Horizon pacing, custom `ring_titles`, and zero bloat. |
| **Strict `$0` / 15–30 Min Day-1 Launchpad** | All **6 Ring 1 Day-1 roots** (with **4 ⚡ 15-Min Wins**) require zero purchases and let a household reach Character Level 2 (`100 XP`) and bloom Ring 2 on Weekend 1. |
| **Peacetime `3.0` Demonstration Rule** | Zero verbal-only `3.0`s: every skill uses **(a) Physical Walkthrough** (physically locate real shutoff/fixture + exact tool and demonstrate step-by-step *without interrupting live service*), **(b) Measurable Peacetime Dry Run** (e.g., thermometer delta for heat/cold sheltering, real zero-grid meal, dry-staged twin-bucket setup), or **(c) Printed Offline Reference Card** that works with zero power/internet. |
| **Dual-Climate & Dual-Housing Parity** | Explicit contingencies for **both extreme heat and extreme cold** (US location-agnostic), plus **apartment/renter-safe `OR` pathways** on every utility, water, cooking, power, thermal, and transit skill. |
| **Horizontal Household Co-Leadership** | Calm, civic, Method III voice for adult peers/spouses/late teens (co-Admin reciprocal sign-off) and reassuring opt-in kid involvement — zero fear-mongering or Method I compliance copy. |
| **Clean Habit Boundary** | **0 habits on Day 1**; exactly **1 Type-B bounded 14-day habit** (`fifo-pantry-rotation`) in Ring 2; seasonal readiness audits are Type-A single-session audits + calendar-anchor setup. |

---

## 3. Unlock Graph & T-Shaped Progression

```mermaid
flowchart LR
  subgraph R1["Ring 1 · 72-HOUR BASELINE (Day 1 Open · 6 $0 Type-A Roots)"]
    FPC["1. family-plan-comms\n(6 skills)"]
    HOB["2. home-outage-baseline\n(6 skills)"]
  end

  CKA["Checkpoint A\n(ep-ring-1: 2+ @ 2.0/domain)"]
  CKB["Checkpoint B\n(ep-ring-1: 1+ @ 3.0/domain)"]

  subgraph R2["Ring 2 · 2-WEEK HOUSEHOLD SYSTEMS (1-Hop 2.0 Entry · 3 Starters/Domain)"]
    WS["3. water-sanitation\n(6 skills)"]
    FOC["4. food-offgrid-cooking\n(6 skills)"]
    TSP["5. thermal-shelter-power\n(5 skills)"]
  end

  subgraph R3["Ring 3 · EXTENDED RESILIENCE & MUTUAL AID (Checkpoint A + Anchor)"]
    MFR["6. medical-family-resilience\n(6 skills)"]
    CMA["7. community-mutual-aid\n(5 skills · Capstone)"]
  end

  HOB -- "utility-shutoff-mapping 2.0" --> WS
  HOB -- "blackout-food-triage 2.0 (OR)" --> FOC
  FPC -- "stay-or-go-decisions 2.0 (OR)" --> FOC
  HOB -- "blackout-co-fire-safety 2.0" --> TSP

  R1 -. "both domains" .-> CKA
  CKA --> MFR
  WS -- "minimal-water-hygiene 2.0" --> MFR
  CKA --> CMA
  FPC -- "offline-comms-navigation 2.0" --> CMA

  R1 -. "1+ @ 3.0/domain" .-> CKB
  R2 -. "1+ @ 2.0/domain" .-> CKB
  CKB -. "Capstone skill" .-> CMA
```

---

## 4. Complete Domain & Skill Map (`2 · 3 · 2` = 7 Domains · 40 Atomic Skills)

> **Legend**: **★ Root** = Day-1 unlocked `$0` Type-A capability · **⚡ 15-Min Win** = Day-1 starter spotlight · **Starter** = unlocked immediately when parent domain opens (`unlock_rules: null`) · *(Habit)* = Type-B bounded 14-day habit experiment (1 total) · **3.0 Mode**: `[Walkthrough]`, `[Dry Run]`, `[Artifact]`, `[14-Day Habit]`. All unlock thresholds are whole numbers (`2.0` or `3.0`); all cross-pack links carry `"soft": true`.

---

### Ring 1 (`ep-ring-1`): RING 1 · 72-HOUR BASELINE *(2 Domains · 12 Skills · 6 Day-1 `$0` Roots)*

#### 1. `family-plan-comms` — Family Plan & Offline Comms *(6 skills · `accent_hint: "#2B6CB0"`)*
*Domain Unlock*: `null` (Day 1)
1. `local-hazards-alerts` — **Local Hazard Profile & Official Alerts** *(★ Root · ⚡ 15-Min Win · `[Artifact + Dry Run]`)*
   - *Peacetime 3.0*: Verifies WEA/county alert channels on household phones, identifies top 3 regional hazards (explicitly including seasonal heat/cold), and prints a 1-page offline Alert & Local Radio card (local NOAA frequency + primary AM/FM stations).
2. `family-comms-reunification` — **Family Comms & Reunification Plan** *(★ Root · ⚡ 15-Min Win · `[Artifact + Dry Run]`)*
   - *Peacetime 3.0*: Prints pocket/fridge Family Emergency Communication Cards (out-of-area relay contact, near-home & out-of-neighborhood meeting spots, school/childcare pickup backups, SMS-over-voice rule) and confirms the out-of-area contact via a quick live test text.
3. `stay-or-go-decisions` — **Stay-or-Go Triggers & 72-Hr Grab Check** *(★ Root · `[Artifact + Dry Run]`)*
   - *Peacetime 3.0*: Writes clear evacuate-vs.-shelter-in-place triggers (fire/smoke, flood, hazmat, unsafe indoor temp/CO) and runs a calm 10-minute dry run staging a 72-hour grab bag strictly from items already at home, noting gaps on a low-cost list.
4. `offline-comms-navigation` — **Offline Info, Maps & Short-Range Comms** *(prereq: `local-hazards-alerts 2.0` · `[Dry Run]`)*
   - *Peacetime 3.0*: Downloads offline regional maps + stages a paper road map, tests airplane-mode GPS & battery-saving settings, and verifies one non-internet info/comms channel (battery/crank NOAA or AM/FM car/portable radio reception check, OR short-range FRS/GMRS channel etiquette check).
5. `documents-cash-effak` — **Vital Documents (EFFAK) & Offline Cash Plan** *(prereq: `family-comms-reunification 2.0` · `[Artifact]`)*
   - *Peacetime 3.0*: Assembles a FEMA EFFAK-aligned grab folder (and/or encrypted offline backup) of key IDs, insurance, medical/school contacts, and home photo inventory, plus a written small-bill offline cash plan tailored to household budget.
6. `calm-family-walkthrough` — **Calm Household Readiness Walkthrough** *(prereq: `family-comms-reunification 2.0` + `stay-or-go-decisions 2.0` · `[Dry Run]`)*
   - *Peacetime 3.0*: Co-leads a calm, reassuring 20-minute household walkthrough (or partner/solo tabletop with Method III role check) covering meeting spots, grab-bag location, and age-appropriate kid participation with zero fear framing.

#### 2. `home-outage-baseline` — Home Outage & Hazard Baseline *(6 skills · `accent_hint: "#D97706"`)*
*Domain Unlock*: `null` (Day 1)
1. `utility-shutoff-mapping` — **Home Utility Shutoffs & Safety Walkthrough** *(★ Root · ⚡ 15-Min Win · `[Walkthrough + Artifact]`)*
   - *Peacetime 3.0*: Physically locates the electrical breaker panel, main water shutoff (or apartment fixture shutoffs + building emergency line), and gas shutoff (if present); locates/stages the exact tool required (shutoff wrench/key); performs a hands-off step-by-step physical walkthrough showing how to operate each *without interrupting live service*; and posts a 1-page shutoff map.
2. `blackout-co-fire-safety` — **Blackout Lighting, Fire & CO Safety** *(★ Root · ⚡ 15-Min Win · `[Dry Run + Walkthrough]`)*
   - *Peacetime 3.0*: Tests all smoke and CO alarms (verifying battery backup), stages flameless LED lighting in key rooms (replacing open-flame candles), and physically walks out the 20-ft outdoor-only CO clearance rule (including apartment balcony/hallway no-combustion rules).
3. `blackout-food-triage` — **Blackout Fridge & Freezer Food Triage** *(★ Root · `[Artifact + Dry Run]`)*
   - *Peacetime 3.0*: Posts a printed 1-page USDA 4-hr fridge / 48-hr freezer triage chart inside a pantry door, verifies appliance temp-check readiness, and executes a 10-minute mock outage triage on the household's actual current fridge/freezer contents (eat-first vs. keep-shut vs. discard sequence).
4. `home-hazard-securing` — **Securing Home & Outage Hazards** *(prereq: `blackout-co-fire-safety 2.0` · `[Walkthrough + Dry Run]`)*
   - *Peacetime 3.0*: Completes a room-by-room hazard audit (tip/fall risks near beds/exits, safe chemical/fuel storage, sturdy shoes/flashlight by beds, and fire extinguisher gauge check + hands-off PASS walkthrough) and implements at least two renter-safe fixes.
5. `vehicle-stranded-readiness` — **Seasonal Vehicle & Transit Stranding Readiness** *(prereq: `blackout-co-fire-safety 2.0` · `[Dry Run + Walkthrough]`)*
   - *Peacetime 3.0*: **Driver Track** — stages a seasonal car stranding bin (water, warm layer/blanket, snacks, flashlight, cable, heat/cold essentials) and walks through tailpipe-clear CO safety + stay-with-vehicle rules; **OR Car-Free/Transit Track** — builds a compact walk-home/stranded pouch + printed offline walking route map.
6. `readiness-audit-cadence` — **Baseline Readiness Audit & Maintenance Anchors** *(prereq: `utility-shutoff-mapping 2.0` + `blackout-food-triage 2.0` · `[Artifact]`)*
   - *Peacetime 3.0*: Completes one baseline household readiness audit using a 1-page checklist (water, food, meds, power, docs, seasonal heat/cold gear), prioritizes the top 3 incremental 2×4 upgrades, and installs two recurring twice-yearly calendar reminders (e.g., daylight-saving clock changes).

---

### Ring 2 (`ep-ring-2`): RING 2 · 2-WEEK HOUSEHOLD SYSTEMS *(3 Domains · 17 Skills · 1-Hop `2.0` Entry)*

#### 3. `water-sanitation` — Water & Off-Grid Sanitation *(6 skills · `accent_hint: "#0D9488"`)*
*Domain Unlock*: `home-outage-baseline.utility-shutoff-mapping 2.0` (`soft: true`)
1. `water-storage-math` — **14-Day Water Math & Container Strategy** *(Starter · `[Artifact + Dry Run]`)*
   - *Peacetime 3.0*: Calculates the household's exact 14-day water budget (1 gal/person/day baseline + heat/cooking/infant/pet margins), maps food-grade storage suited to the actual house or apartment footprint (jugs, stackable bricks, or bathtub-bladder plan), and stages/date-labels at least a starter 3-day water reserve.
2. `household-water-treatment` — **Household Water Boiling, Bleach & Filtration** *(Starter · `[Artifact + Dry Run]`)*
   - *Peacetime 3.0*: Prints a CDC disinfection quick-reference card (rolling boil times; 5–6% vs. 8.25% unscented bleach drop ratios for clear vs. cloudy water), demonstrates safe cloth/coffee-filter pre-filtering + exact measured disinfection dosing on clean tap water (with 30-min wait check), and documents boil-water advisory hygiene rules.
3. `minimal-water-hygiene` — **Water-Conserving Hygiene & Infection Control** *(Starter · `[Dry Run + Artifact]`)*
   - *Peacetime 3.0*: Assembles and tests a working minimal-water handwashing station (spigot jug/pump bottle + catch basin + soap/sanitizer), measures water consumed per wash, and writes a 1-page household hygiene & surface-sanitizing checklist covering infant/elder/menstrual needs.
4. `home-water-harvesting` — **Harvesting Hidden Home Water Safely** *(prereq: `water-storage-math 2.0` · `[Walkthrough]`)*
   - *Peacetime 3.0*: Distinguishes safe emergency sources (water heater, untreated toilet *tank*, melted ice) from unsafe ones (radiators, chemically treated bowls), physically locates the water heater shutoff/breaker/drain valve + hose/container and walks through the safe draining steps *without draining the tank* — **OR Apartment Track**: demonstrates pre-event clean bathtub-liner/container staging + building shutoff/water-riser coordination plan.
5. `twin-bucket-sanitation` — **Off-Grid Twin-Bucket Emergency Sanitation** *(prereq: `minimal-water-hygiene 2.0` · `[Dry Run]`)*
   - *Peacetime 3.0*: Dry-stages a complete liquid/solid-separated twin-bucket emergency toilet setup (heavy-duty liners, carbon cover such as sawdust/peat/cat litter, snug lids, clear labels) and walks through odor/pathogen control and safe post-event disposal (including apartment-safe sealed storage).
6. `waste-sewer-containment` — **Sewer Outage, Graywater & Trash Containment** *(prereq: `twin-bucket-sanitation 2.0` · `[Artifact + Walkthrough]`)*
   - *Peacetime 3.0*: Produces a 1-page household waste & sewer contingency plan covering no-flush triggers, drain backflow protection walkthrough, 14-day sealed containment for food scraps/diapers/medical trash when pickup halts, and safe graywater handling (yard dispersion vs. apartment sink/sealed containment).

#### 4. `food-offgrid-cooking` — 2-Week Food & Off-Grid Cooking *(6 skills · `accent_hint: "#65A30D"`)*
*Domain Unlock*: `home-outage-baseline.blackout-food-triage 2.0` OR `family-plan-comms.stay-or-go-decisions 2.0` (`soft: true`)
1. `pantry-calorie-planning` — **14-Day 'Store What You Eat' Pantry Plan** *(Starter · `[Artifact]`)*
   - *Peacetime 3.0*: Builds a realistic 14-day household menu & calorie/protein check using foods the family actually eats (kid comfort foods, allergies, infant/elder dietary needs), reconciled against current pantry stock to list specific affordable shelf-stable additions.
2. `no-cook-emergency-meals` — **Zero-Fuel & No-Cook Balanced Meals** *(Starter · `[Dry Run]`)*
   - *Peacetime 3.0*: Prepares and serves one complete, balanced zero-power/zero-heat household meal (using a manual can opener, shelf-stable proteins/grains/produce, and minimal cleanup) and confirms family/kid acceptability.
3. `off-grid-cooking-safety` — **Safe Off-Grid Cooking & Fuel Budgeting** *(Starter · `[Dry Run]`)*
   - *Peacetime 3.0*: Prepares one hot meal or hot water safely using a housing-appropriate off-grid setup with zero safety violations — **Yard/Outdoor Track**: outdoor-only camp stove or grill ≥20 ft from openings with wind block, fire extinguisher/water bucket, and 14-day fuel calculation; **OR Apartment/No-Flame Track**: safe indoor-rated electric-free meal method (thermos/retained-heat rehydration, battery-station kettle load test, or strictly indoor-rated chafing gel with window ventilation & CO alarm) + zero indoor-charcoal/propane rules.
4. `fifo-pantry-rotation` — **FIFO Deep-Pantry Rotation Rhythm** *(prereq: `pantry-calorie-planning 2.0` · *(Habit)* · `[14-Day Habit]`)*
   - *Peacetime 3.0*: Organizes a pantry section with First-In-First-Out (FIFO) date labeling and completes a bounded **14-day rotation experiment** (cooking ≥2 meals from oldest stock and adding 2–4 shelf-stable items during normal grocery runs, with graceful reset after a missed week).
5. `bulk-staples-low-water` — **Low-Water, Low-Fuel Cooking & Stretching** *(prereq: `off-grid-cooking-safety 2.0` · `[Dry Run]`)*
   - *Peacetime 3.0*: Demonstrates one low-water/low-fuel cooking technique (pre-soaking pasta/grains/beans, insulated retained-heat finish, or stretching perishables into shelf-stable bases) while measuring water and fuel time saved.
6. `off-grid-dishwashing-pests` — **Minimal-Water Dishwashing & Pest Control** *(prereq: `no-cook-emergency-meals 2.0` · `[Dry Run + Walkthrough]`)*
   - *Peacetime 3.0*: Cleans up a full household meal using a 3-basin minimal-water wash/rinse/sanitize setup (or foil/disposable wipe-clean strategy), measures total water used, and audits pantry staples for airtight rodent/insect protection.

#### 5. `thermal-shelter-power` — Thermal Shelter & Backup Power *(5 skills · `accent_hint: "#EA580C"`)*
*Domain Unlock*: `home-outage-baseline.blackout-co-fire-safety 2.0` (`soft: true`)
1. `extreme-cold-microclimate` — **Extreme Cold Indoor Warm-Zone Sheltering** *(Starter · `[Dry Run]`)*
   - *Peacetime 3.0*: Selects the best interior warm room, builds a dry-run thermal microclimate (draft-blocked doors/windows, indoor tent or insulated sleeping pad zone off cold floors, dry wool/synthetic layers for adults and kids), and uses a **thermometer** to log baseline vs. microclimate temperature retention over 30–60 minutes.
2. `extreme-heat-passive-cooling` — **Extreme Heat Passive Cooling & Triggers** *(Starter · `[Dry Run + Artifact]`)*
   - *Peacetime 3.0*: Runs a passive-cooling dry run in the home (blocking sun-facing window solar gain, staging cross-ventilation/night-flush airflow, and testing evaporative wet-cloth/battery-fan cooling with a **thermometer** verifying measurable cooling efficacy), paired with a printed hydration/electrolyte sheet and objective cooling-center evacuation triggers.
3. `backup-power-readiness` — **Backup Power Budgeting, Batteries & Generators** *(Starter · `[Artifact + Dry Run/Walkthrough]`)*
   - *Peacetime 3.0*: Builds a prioritized household Watt-hour budget (Tier 1 medical/comms/lighting → Tier 2 cooling/fridge → Tier 3 morale) and completes one housing-appropriate check: **Battery/Apartment Track** — charges and runs a critical load (phone + battery fan/lamp/radio) on a power bank or portable power station (plus solar panel if owned) logging actual runtime; **OR Generator Track** — performs a safe outdoor-only physical walkthrough (20-ft clearance, wind direction, heavy-gauge outdoor cord or transfer switch, zero backfeeding, safe fuel storage).
4. `cold-heating-pipe-defense` — **Safe Cold Heating & Pipe Freeze Defense** *(prereq: `extreme-cold-microclimate 2.0` · `[Walkthrough]`)*
   - *Peacetime 3.0*: Audits heating hazards (lethal indoor ovens/grills/unvented heaters; safe indoor-rated heater clearances + battery CO alarm check) and performs a hands-off physical walkthrough of freeze-defense steps (locating exterior/vulnerable pipes, cabinet doors, trickle-drip faucets, shutoff/drain path — **OR Apartment Track**: radiator/window draft protocol + landlord emergency freeze procedure).
5. `indoor-air-smoke-sealing` — **Indoor Air Quality, Wildfire Smoke & Room Sealing** *(prereq: `extreme-heat-passive-cooling 2.0` OR `extreme-cold-microclimate 2.0` · `[Walkthrough + Dry Run]`)*
   - *Peacetime 3.0*: Selects a clean-air room, walks through HVAC recirculation/shutoff controls, tests or dry-stages one clean-air method (HEPA unit check, MERV-13 filter/box-fan Corsi-Rosenthal dry-fit, or painter's-tape/plastic sealing kit with CO₂/heat time-limit rules), and verifies N95/KN95 fit for household members.

---

### Ring 3 (`ep-ring-3`): RING 3 · EXTENDED RESILIENCE & MUTUAL AID *(2 Domains · 11 Skills · Checkpoint A + Anchor)*

#### 6. `medical-family-resilience` — Medical Continuity & Family Calm *(6 skills · `accent_hint: "#E11D48"`)*
*Domain Unlock*: Checkpoint A (`ep-ring-1`: `2+` skills @ `2.0` in each Ring 1 domain, `soft: true`) + `water-sanitation.minimal-water-hygiene 2.0` (`soft: true`)
1. `medication-device-continuity` — **14-Day Medications, Cold-Chain & Powered Devices** *(Starter · `[Artifact]`)*
   - *Peacetime 3.0*: Prints a complete household medication & allergy card (Rx list, pharmacy/prescriber numbers, pediatric weight-based OTC dosing chart), outlines a 14-day refill/buffer plan, and documents cold-chain storage (insulated/evaporative cooler pack) + utility Medical Baseline / backup power planning for powered devices (CPAP, nebulizer, oxygen).
2. `adult-psychological-first-aid` — **Psychological First Aid & Caregiver Pacing** *(Starter · `[Dry Run + Artifact]`)*
   - *Peacetime 3.0*: Role-plays or walks through two multi-day outage stress scenarios applying NCTSN/Red Cross PFA (*Look–Listen–Link* + grounding, zero toxic positivity) and writes a caregiver pacing card (rest shifts, rumor breaks, and 988/professional escalation triggers).
3. `supporting-kids-in-disruption` — **Supporting Kids Through Prolonged Outages** *(Starter · `[Artifact + Dry Run]`)*
   - *Peacetime 3.0*: Drafts an honest, reassuring age-appropriate outage explanation script (facts + safety plan, zero fear framing), builds a predictable daily outage rhythm card, and stages a `$0`–low-cost screen-free kid comfort/activity kit from items already at home.
4. `delayed-ems-home-care` — **Home Illness Care & Red-Flag Triage When EMS Is Delayed** *(prereq: `medication-device-continuity 2.0` · `[Dry Run + Artifact]`)*
   - *Peacetime 3.0*: Mixes a sample Oral Rehydration Solution (ORS) batch (pre-measured packet OR verified WHO/CDC salt-sugar-water ratio verified against a printed card), sets up a mock household sick-room isolation & fever/hydration tracking log, and accurately sorts 6 realistic scenarios into home care vs. immediate-911/ER red flags.
5. `household-morale-agreements` — **Household Morale & Method III Outage Roles** *(prereq: `adult-psychological-first-aid 2.0` · `[Dry Run + Artifact]`)*
   - *Peacetime 3.0*: Co-facilitates a calm 15-minute Method III household check-in (or solo-plus-buddy plan) agreeing on shared outage roles (water/meals, kid play, updates, rest rotations) and a no-blame cabin-fever reset signal.
6. `pets-vulnerable-care` — **Care Plans for Pets, Infants, Elders & Access Needs** *(prereq: `medication-device-continuity 2.0` · `[Artifact]`)*
   - *Peacetime 3.0*: Builds a 14-day continuity card for one real (or scenario-assigned) higher-needs dependent — pet, infant/toddler, older adult, or sensory/mobility need — verifying specific water, food, medication, thermal, and evacuation adaptations.

#### 7. `community-mutual-aid` — Neighbors & Community Mutual Aid *(5 skills · `accent_hint: "#7C3AED"`)*
*Domain Unlock*: Checkpoint A (`ep-ring-1`: `2+` skills @ `2.0` in each Ring 1 domain, `soft: true`) + `family-plan-comms.offline-comms-navigation 2.0` (`soft: true`)
1. `neighbor-readiness-mapping` — **Map Your Neighborhood & Neighbor Check-Ins** *(Starter · `[Artifact + Dry Run]`)*
   - *Peacetime 3.0*: Builds a respectful, lightweight *Map Your Neighborhood* contact card for 3–5 immediate neighbors (gathered naturally with zero snooping), prints high-contrast `OK` / `HELP` window signs, and notes any nearby isolated/elderly neighbors for safe welfare check-ins.
2. `information-rumor-hygiene` — **Offline Information Hygiene & Disaster Scam Defense** *(Starter · `[Dry Run + Artifact]`)*
   - *Peacetime 3.0*: Applies a 3-step official-source verification checklist across 3 realistic disaster rumor/scam scenarios (fake FEMA fees, fake utility shutoff threats, unverified panic rumors) and adds verified official local numbers/stations to the printed offline info card.
3. `official-relief-navigation` — **Navigating 211, EOC, Shelters & Relief Hubs** *(Starter · `[Artifact]`)*
   - *Peacetime 3.0*: Researches and prints a 1-page Local Relief Directory for the learner's real county/city (211, county Emergency Management, nearest Red Cross / municipal cooling & warming centers, food/water POD distribution hubs, and FEMA damage-documentation basics).
4. `mutual-aid-interconnection` — **Plugging Into Community Mutual Aid Safely** *(prereq: `neighbor-readiness-mapping 2.0` + `official-relief-navigation 2.0` · `[Artifact]`)*
   - *Peacetime 3.0*: Identifies 2–3 real existing local civic, faith, school, or neighborhood mutual-aid networks, documenting how to request help cleanly without stigma, how to share surplus/skills within household boundaries, and safe food/water-sharing hygiene.
5. `two-week-simulation-capstone` — **Household Resilience Dry-Run (Capstone)** *(prereq: Checkpoint B [`ep-ring-1` `1+` @ `3.0`/domain + `ep-ring-2` `1+` @ `2.0`/domain, `soft: true`] + `domain_count(community-mutual-aid, min_level=2.0, count=3)` · `[Dry Run + Artifact]`)*
   - *Peacetime 3.0*: Completes a calm, opt-in household resilience simulation — **Live Mini-Outage Track**: 12–24 hours simulating no grid power/internet (staged lighting, offline info, zero-grid meal, minimal-water handwashing, family morale rhythm); **OR Dual-Climate Tabletop Track**: 90-minute Day 1 → Day 14 walkthrough for both extreme heat and extreme cold — followed by a 1-page after-action debrief updating the household gap list.

---

## 5. Verification & Build Status

1. **Blueprint & Contracts**: Completed ([`docs/BLUEPRINT.md`](BLUEPRINT.md), [`docs/CONTRACTS.md`](CONTRACTS.md), [`AGENTS.md`](../AGENTS.md)).
2. **Validator & Custom Icons**: Completed ([`scripts/validate_ep.py`](../scripts/validate_ep.py) + 7 monochrome `24×24` SVG domain emblems in `packs/ep-ring-N/icons/`).
3. **Live Resource Verification**: Completed (all 52 unique external `https://` URLs live-verified HTTP 200 and all book ISBN-13 check digits verified).
4. **3-Ring Pack Build & Audits**: Completed (`ep-ring-1`, `ep-ring-2`, `ep-ring-3` — 7 domains, 40 skills, 123 Schema v2 quiz items), passing standalone, combined, and live `lifeCurriculum` co-install validation with 0 errors and 0 warnings plus four independent clean-context SME/panel audits.
