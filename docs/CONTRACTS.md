# EmergencyPrep — Pack Architecture & Schema Contracts

> **Single Source of Truth** for all EmergencyPrep packs (`packs/ep-ring-1..3`), domains, skills, v2 quizzes, resources, custom SVG icons, and automated validation (`scripts/validate_ep.py`).
> Built strictly against **[LifeCurriculum](https://github.com/mile357/lifeCurriculum)** (`lc_engine/packs.py`, `lc_engine/graph.py`, `lc_engine/icons.py`, `lc_engine/sync.py`) with **zero core edits**.

---

## 1. Multi-Tree Identity & 3-Ring Pack Layout

EmergencyPrep ships as three modular ring packs sharing a single `tree_id` so LifeCurriculum groups them into one independent, opt-in skill tree alongside `life-curriculum` (and any other installed trees):

```text
packs/
├── ep-ring-1/                  # RING 1 · 72-HOUR BASELINE (2 domains · 12 skills · 6 Day-1 roots)
│   ├── pack.json
│   ├── icons/                  # Monochrome 24×24 SVGs (<domain-id>.svg)
│   └── domains/
│       └── <domain-id>/
│           ├── domain.json
│           ├── quiz.json
│           └── skills/
│               └── <skill-slug>.json
├── ep-ring-2/                  # RING 2 · 2-WEEK HOUSEHOLD SYSTEMS (3 domains · 17 skills)
└── ep-ring-3/                  # RING 3 · EXTENDED RESILIENCE & MUTUAL AID (2 domains · 11 skills)
```

### Shared Tree Metadata (`pack.json`)
Every `packs/ep-ring-N/pack.json` MUST include:
- `"id"`: `"ep-ring-1"` | `"ep-ring-2"` | `"ep-ring-3"` (matching folder name)
- `"version"`: semantic version string (e.g. `"1.0.0"`)
- `"tree_id"`: `"emergency-prep"`
- `"tree_name"`: `"Emergency Preparedness"`
- `"ring_horizon_label"`: `"Resilience Domains Ahead"`
- `"ring_titles"`:
  ```json
  {
    "1": "RING 1 · 72-HOUR BASELINE",
    "2": "RING 2 · 2-WEEK HOUSEHOLD SYSTEMS",
    "3": "RING 3 · EXTENDED RESILIENCE & MUTUAL AID"
  }
  ```
- `"source_repo"`: `"https://github.com/mile357/EmergencyPrep"`
- `"source_branch"`: `"main"`
- `"source_path"`: `"packs/ep-ring-N"`
- Every pack (`ep-ring-1..3/pack.json`) MUST provide `"tree_description"` (clearly noting late-teen/adult household scope, horizontal co-leadership sign-off, and `life-curriculum`'s `first-aid-response` & `outdoors-wilderness` as optional companion domains).
- Rings 2–3 use soft `"recommends"` (NEVER hard `"requires"`) referencing earlier `ep-ring-*` packs so every ring pack can be installed, enabled, or validated standalone without forcing hard pack locks or fusing with `life-curriculum`.

---

## 2. Unlock Graph, `ring_breadth` Isolation & Cross-Pack Contracts

### 2.1 Zero Cross-Tree Bleed (`pack_id` Isolation)
- Every `ring_breadth` rule in EmergencyPrep MUST specify an explicit `"pack_id"` (`"ep-ring-1"` or `"ep-ring-2"`) AND `"soft": true`:
  - **Checkpoint A** (Ring 3 domains):
    ```json
    { "type": "ring_breadth", "ring": 1, "min_level": 2.0, "count_per_domain": 2, "pack_id": "ep-ring-1", "soft": true }
    ```
  - **Checkpoint B** (Ring 3 capstone `community-mutual-aid.two-week-simulation-capstone` — dual-ring breadth exercising Ring 1 & Ring 2):
    ```json
    { "type": "ring_breadth", "ring": 1, "min_level": 3.0, "count_per_domain": 1, "pack_id": "ep-ring-1", "soft": true },
    { "type": "ring_breadth", "ring": 2, "min_level": 2.0, "count_per_domain": 1, "pack_id": "ep-ring-2", "soft": true }
    ```
- Omitting `"pack_id"` on `ring_breadth` is a **hard validation error** in `scripts/validate_ep.py`, because without it `lc_engine/graph.py` could evaluate against another tree's Ring 1 domains when co-installed.

### 2.2 Cross-Pack `"soft": true` & Whole-Number Thresholds
- Every `unlock_rules` clause that references a skill or domain belonging to a different pack MUST set `"soft": true` so each ring pack validates cleanly standalone.
- When multiple rings (or all 3 rings) are validated together, every `"soft": true` target referencing a loaded EmergencyPrep domain MUST resolve to an actual skill/domain ID (zero typos).
- Every `"min_level"` across all domain and skill `unlock_rules` MUST be a **whole number** (`2.0` or `3.0`). Fractional unlock thresholds (`1.5`, `2.5`) are forbidden.
- All 7 `domain_id`s and 40 `skill_id`s (`<domain-id>.<skill-slug>`) MUST be globally unique and have **zero collisions** when co-installed alongside `lifeCurriculum/packs`.
- The full domain + skill dependency graph MUST be strictly acyclic (`detect_cycles == []`).

---

## 3. Domain & Skill File Contracts

### 3.1 `domain.json`
- Required non-empty strings: `id` (matching directory name), `name`, `short_name`, `description`.
- `ring`: integer `1`, `2`, or `3` matching the parent `ep-ring-N` pack.
- `order`: numeric display order (`1..2` in Ring 1, `3..5` in Ring 2, `6..7` in Ring 3).
- `icon`: lowercase icon slug matching `packs/ep-ring-N/icons/<domain-id>.svg` (`icon == id`).
- `accent_hint`: valid CSS hex color string.
- `unlock_rules`: `null` for Ring 1 domains; blueprint-defined composable rules for Rings 2–3 (with 3 immediately open starter skills per Ring 2–3 domain upon unlock).

### 3.2 `<skill-slug>.json`
- Filename is `<skill-slug>.json`; internal `"id"` MUST be `"<domain-id>.<skill-slug>"`, and `"domain_id"` MUST match the parent domain directory.
- Required non-empty fields: `id`, `domain_id`, `name`, `summary`, numeric `order`, explicit `skill_type`, `unlock_rules` (`null` or rule object), `scale`, and `resources`.
- **Explicit `skill_type`** (MUST be written on disk in every file — never omitted):
  - `"capability"` (Type A): single-session demonstration, physical walkthrough, dry run, or offline artifact.
  - `"habit"` (Type B): bounded 14-day habit experiment with graceful reset.
  - **Zero habits on Ring 1 Day-1 roots** (`ring == 1` and empty `unlock_rules`).
  - Exactly **1 Type-B habit** across the 40-skill catalog: `food-offgrid-cooking.fifo-pantry-rotation` (Ring 2).

### 3.3 Marzano `scale` Contract & Peacetime `3.0` Observability Standard
Exact scale keys `["2.0", "3.0", "4.0"]`:
- **`scale["2.0"]`**:
  - `label` MUST equal `"Foundational Knowledge"`.
  - Purely declarative, recognition, and scenario-judgment criteria (100% quiz-assessable; zero physical demos smuggled into `2.0`).
- **`scale["3.0"]` (Peacetime Observability + Renter/Homeowner Parity + Paper-First Artifacts)**:
  - Must be verifiable in **peacetime** without waiting for a real disaster and without degrading into verbal Q&A. Every `3.0` uses one or more of four approved observable patterns:
    1. **Physical Walkthrough (for non-destructive / emergency-only actions)**: Physically locate the real fixture (e.g., main gas/water shutoff, breaker panel, water heater drain valve, vulnerable pipes) AND the exact required tool, and demonstrate step-by-step how to operate it *without actually interrupting live service*.
    2. **Measurable Peacetime Dry Run**: Build and execute the actual setup outside extreme weather and verify efficacy with a real measurement (e.g., thermometer delta in a 1-room warm zone or passive-cooling test; timed zero-power meal prep; measured water usage in minimal-water handwashing/dishwashing; live battery-station runtime check; dry-staged lined twin-bucket kit).
    3. **Paper-First Offline Reference Artifact**: Produce a durable, printed 1-page offline card or kit folder (shutoff map, Family ICE/Reunification card, USDA blackout triage chart, CDC bleach dilution chart, local 211/EOC/cooling-center directory, Rx/dosing list) usable with zero power or internet. Self-chosen checklists and reference cards count as **full `3.0` mastery** unless unassisted recall is itself life-safety critical.
    4. **Bounded 14-Day Experiment** *(Type-B `fifo-pantry-rotation` only)*: Verified over 14 days with explicit graceful recovery.
  - **Zero-Purchase Day-1 Launchpad**: All 6 Ring 1 Day-1 roots MUST be achievable with **`$0` in new purchases** using items already in the home.
  - **Housing & Budget Equity**: Every utility, water-storage, cooking, thermal, power, and stranding skill MUST include an explicit **apartment/renter-safe pathway** (`OR` track) alongside homeowner tracks.
  - **Safety-Critical Floor**: Skills involving CO, combustion, electricity, gas, bleach/sanitation, or extreme heat/cold MUST state an explicit zero-safety-violation floor.
- **`scale["4.0"]`**:
  - `label` MUST contain `"complete at least one"` (case-insensitive — canonical: `"Above & Beyond (Complete at least one)"`).
  - Provide **both** a solo-household transfer/optimization pathway AND a horizontal, non-coercive peer/family mentoring pathway (Active Listening, Method III agreements, zero lecturing or fear-mongering).
- **Banned Anti-Pattern Phrases** (zero occurrences anywhere in `2.0`, `3.0`, or `4.0` criteria):
  - Gordon/neurodiversity bans: `without prompting`, `without reminder(s)`, `without needing reminder(s)`, `without arguing`, `without sulking`, forced `eye contact`, `actual paystub(s)`.
  - Scope/tone bans: `doomsday`, `shtf`, `looters`, `bug out` *(prefer `evacuate` / `grab bag` / `go-bag`)*, `societal/civilization collapse`, `survivalist`, `weapons`, `firearms`.

---

## 4. Resource & ISBN-13 Contract

Every skill JSON MUST include `"resources"` with **`>= 1` live-verified resource**. Each resource object requires:
- Non-empty strings: `title`, `author_or_source`, `duration_or_scope`, `notes`.
- `type`: one of `"book"`, `"video"`, `"guide"`, `"interactive"`.
- `age_band`: strictly **`"all-ages"`** or **`"12-18"`** (never `"8-12"` or `"adult"` — stays 100% compatible with `lc_engine/graph.py` while respecting the late-teen/adult audience).
- `covers_levels`: non-empty list subset of `["2.0", "3.0", "4.0"]`.
- `url`:
  - Required and non-empty when `type != "book"`.
  - Whenever present and non-empty, MUST be a valid, live-verified `https://` URL with zero whitespace.
- `isbn`:
  - Required on EVERY `type == "book"` resource; 13 digits passing the standard **ISBN-13 modulo-10 check digit**.
- `co_review_recommended`: optional boolean (`false` by default).
- Preferred primary sources: Ready.gov (FEMA), Oregon OEM / Washington EMD *Be 2 Weeks Ready*, CDC, EPA, USDA FoodSafety.gov, American Red Cross, NCTSN (Psychological First Aid), NWS / NOAA, and NFPA.

---

## 5. Placement Quiz v2 Contract (`quiz.json`)

Every domain MUST ship a Schema v2 `quiz.json` strictly capped at Level `2.0`:
- `"schema_version"`: `2`, `"domain_id"`: matches folder, `"title"`: non-empty, `"max_level"`: `2.0`.
- `"skill_checks"`: covers **100% of enabled skills** in the domain (zero missing, zero duplicate `skill_id`s).
- Per-skill `questions`:
  - **3–4 items per skill** (strictly **4** if `scale["2.0"].criteria` has 4 bullets; `>= k` if `k > 4`).
  - Unique question `id`, non-empty `prompt`, non-empty 1-sentence `explanation`, valid `criterion_index` covering **100% of `2.0` criteria**.
  - **`"critical_safety": true`** MUST be set on every life-safety hazard item (20-ft CO/generator clearance, zero indoor grilling/ovens-for-heat/unvented combustion, bleach disinfection/chemical-mixing safety, gas-leak evacuation & utility safety, severe heatstroke/hypothermia/dehydration red flags, unsafe water/food spoilage).
  - `options`: **3–4 non-unsure options** (exactly 1 `"correct": true`) PLUS **exactly 1 `"is_unsure": true`** option (`"correct": false`).
  - **Anti-Length-Bias Gate**: No question may trigger `corr_len > max_wrong * 1.65 and (corr_len - max_wrong) >= 25`.

---

## 6. Custom SVG Icon Contract (`icons/*.svg`)

Every pack provides custom monochrome vector emblems in `packs/ep-ring-N/icons/<domain-id>.svg` validated via `lc_engine.icons.parse_svg_icon_file`:
- Filename stem MUST match `^[a-z0-9][a-z0-9._-]{0,127}$` and match the domain's `"icon"` field.
- Root `<svg>` with `viewBox="0 0 24 24"`, `fill="none"`, `stroke="currentColor"`, `stroke-width="2"`.
- Max `64 KB`, max `64` primitives (`path`, `circle`, `ellipse`, `rect`, `line`, `polyline`, `polygon`, optional `<g>`).
- Zero `<!DOCTYPE`, `<!ENTITY`, `<script>`, `<style>`, `<foreignObject>`, `<image>`, `<use>`, `<a>`, `<animate>`, `on*`, or `href`/`xlink:href`.

---

## 7. Key Architectural Decisions

| Date | Decision | Rationale | Rejected Alternative |
| :--- | :--- | :--- | :--- |
| 2026-12 | Ship as standalone 3-ring tree (`tree_id: "emergency-prep"`, `ep-ring-1..3`, `2 · 3 · 2` = 7 domains, 40 skills) | Preserves `life-curriculum`'s `5 · 7 · 5` ages 8–18 map, lets late teens/adults opt in cleanly via `+ Tree`, avoids unrelated youth prereqs, and enables custom ring titles. | Bolting onto `life-curriculum` as a 7-domain extension (bloats map to 24 domains) or crushing into 1–2 junk-drawer domains. |
| 2026-12 | Adopt Physical Walkthrough + Measurable Peacetime Dry-Run + Printed Offline Artifact `3.0` standard | Prevents `3.0` from collapsing into verbal Q&A while staying safe and practical in peacetime (never requiring turning off live gas or waiting for a real blackout). | Verbal *"explains what they would do"* at `3.0` (duplicates `2.0`) or requiring live service interruption/real disasters. |
| 2026-12 | Enforce dual housing equity (homeowner + apartment/renter `OR` tracks) and unify battery stations & generators into `backup-power-readiness` | Ensures apartment renters and tight-budget households can reach full `3.0` mastery safely without yard-only generators or water-heater access. | Homeowner-only generator, water-heater, and propane-grill gates. |
| 2026-12 | Mandate `"pack_id": "ep-ring-1"` + `"soft": true` on all `ring_breadth` rules and keep zero hard `requires` links to `life-curriculum` | Guarantees zero cross-tree bleed when co-installed alongside `life-curriculum` and standalone validation for every ring pack. | Using `core_only: true` or hard cross-tree `requires` (would fuse trees or leak breadth across trees). |
| 2026-12 | Exclude acute CPR/trauma (`first-aid-response`) and wilderness hunting/foraging (`outdoors-wilderness`); keep weapons out | Keeps scope focused cleanly on 1–2 week household continuity without duplicating `life-curriculum` or drifting into doomsday/wilderness genres. | Re-authoring CPR/tourniquets/foraging inside EmergencyPrep. |
