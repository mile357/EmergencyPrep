#!/usr/bin/env python3
"""Zero-dependency technical & curriculum quality validator for EmergencyPrep.

Validates EmergencyPrep packs (`packs/ep-ring-1..3`) against LifeCurriculum's
strict Schema v2, unlock DAG, SVG icon sanitizer, editorial quality gates, and
co-install isolation alongside `lifeCurriculum/packs`.

Uses LifeCurriculum's real `lc_engine` modules whenever `--life-curriculum-dir`
(or `$LIFE_CURRICULUM_DIR` / sibling `../lifeCurriculum`) is readable, and falls
back to an identical pure-Python parity validator when run standalone (unless
`--require-lc-engine` is set).
"""

from __future__ import annotations

import argparse
import copy
import json
import math
import os
import re
import sys
import tempfile
import urllib.parse
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Optional

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PACKS_DIR = REPO_ROOT / "packs"
DEFAULT_LIFE_CURRICULUM_DIR = Path(
    os.environ.get("LIFE_CURRICULUM_DIR") or str(REPO_ROOT.parent / "lifeCurriculum")
)

EXPECTED_TREE_ID = "emergency-prep"
EXPECTED_TREE_NAME = "Emergency Preparedness"
EXPECTED_HORIZON_LABEL = "Resilience Domains Ahead"
EXPECTED_SOURCE_REPO = "https://github.com/mile357/EmergencyPrep"
EXPECTED_RING_TITLES = {
    "1": "RING 1 · 72-HOUR BASELINE",
    "2": "RING 2 · 2-WEEK HOUSEHOLD SYSTEMS",
    "3": "RING 3 · EXTENDED RESILIENCE & MUTUAL AID",
}

EP_ALLOWED_AGE_BANDS = {"all-ages", "12-18"}
EXPECTED_HABIT_SKILLS = {"food-offgrid-cooking.fifo-pantry-rotation"}
SAFETY_CRITICAL_DOMAINS = {
    "home-outage-baseline",
    "water-sanitation",
    "food-offgrid-cooking",
    "thermal-shelter-power",
    "medical-family-resilience",
}

# Known LifeCurriculum pack & domain IDs used for collision checks even in standalone fallback mode.
KNOWN_LIFE_CURRICULUM_PACK_IDS = {
    "core",
    "life-ring-1",
    "life-ring-2",
    "life-ring-3",
    "example-extension",
    "backcountry-aquatics",
}
KNOWN_LIFE_CURRICULUM_DOMAIN_IDS = {
    "safety-readiness",
    "everyday-craft-home",
    "communication-agency",
    "everyday-math-money",
    "self-leadership-habits",
    "cooking-nutrition",
    "digital-life-tech",
    "outdoors-wilderness",
    "first-aid-health",
    "first-aid-response",
    "home-maintenance-trades",
    "movement-body-health",
    "backcountry-aquatics",
    "personal-finance",
    "rhetoric-philosophy",
    "science-world",
    "civics-law-community",
    "relationships-social",
    "career-tech-logistics",
    "career-adult-logistics",
}

# Editorial & scope anti-patterns prohibited by LifeCurriculum and EmergencyPrep contracts
BANNED_CRITERIA_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\bwithout prompting\b", re.I), "avoid 'without prompting' (Gordon/neurodiversity gate)"),
    (re.compile(r"\bwithout reminders?\b", re.I), "avoid 'without reminders' (executive-function/compliance gate)"),
    (re.compile(r"\bwithout needing reminders?\b", re.I), "avoid 'without needing reminders'"),
    (re.compile(r"\bwithout arguing\b", re.I), "avoid 'without arguing' (Method I compliance framing)"),
    (re.compile(r"\bwithout sulking\b", re.I), "avoid 'without sulking' (shaming/compliance framing)"),
    (
        re.compile(r"(?<!no forced )(?<!zero forced )\beye contact\b", re.I),
        "avoid requiring 'eye contact' (neurotypical conformity gate)",
    ),
    (
        re.compile(r"\bactual paystubs?\b", re.I),
        "avoid 'actual paystubs' without mock/allowance equivalent (age equity)",
    ),
    (re.compile(r"\bdoomsday\b", re.I), "avoid 'doomsday' (calm civic framing gate)"),
    (re.compile(r"\bshtf\b", re.I), "avoid 'SHTF' (calm civic framing gate)"),
    (re.compile(r"\blooters?\b", re.I), "avoid 'looters' (calm civic framing gate)"),
    (re.compile(r"\bbug[\s-]out\b", re.I), "avoid 'bug out' (prefer 'evacuate' / 'go-bag' / 'grab bag')"),
    (re.compile(r"\bsurvivalist\b", re.I), "avoid 'survivalist' (calm civic framing gate)"),
    (re.compile(r"\bweapons?\b", re.I), "avoid 'weapons' (explicit non-goal)"),
    (re.compile(r"\bfirearms?\b", re.I), "avoid 'firearms' (explicit non-goal)"),
    (re.compile(r"\b(societal|civilization)\s+collapse\b", re.I), "avoid collapse/doomsday framing"),
]


# =============================================================================
# Built-in Pure-Python Parity Implementation of lc_engine (Fallback Mode)
# Mirrors lc_engine/icons.py, lc_engine/packs.py, and lc_engine/graph.py 1:1.
# =============================================================================

_VALID_SCALE_KEYS = {"2.0", "3.0", "4.0"}
_VALID_HALF_STEPS = {0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0}
_VALID_QUIZ_V2_MAX_LEVELS = {0.5, 1.0, 1.5, 2.0}
_VALID_SKILL_TYPES = {"capability", "habit"}
_VALID_RESOURCE_TYPES = {"book", "video", "guide", "interactive"}
_VALID_LC_AGE_BANDS = {"8-12", "12-18", "all-ages"}
_VALID_RESOURCE_LEVELS = {"2.0", "3.0", "4.0"}
_MIN_RING = 1
_MAX_RING = 20
_MAX_RULE_DEPTH = 32

_MAX_ICON_FILE_BYTES = 64 * 1024
_MAX_ICON_SHAPES = 64
_ICON_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,127}$")
_SAFE_PATH_D_RE = re.compile(r"^[0-9eE.+\-,\sMmLlHhVvCcSsQqTtAaZz]+$")
_SAFE_POINTS_RE = re.compile(r"^[0-9eE.+\-,\s]+$")
_FORBIDDEN_XML_RE = re.compile(r"<!\s*(DOCTYPE|ENTITY)\b", re.IGNORECASE)
_ALLOWED_PRIMITIVES = {"path", "circle", "ellipse", "rect", "line", "polyline", "polygon"}
_IGNORED_METADATA_TAGS = {"title", "desc", "metadata", "defs"}
_FORBIDDEN_SVG_TAGS = {
    "script",
    "foreignobject",
    "iframe",
    "object",
    "embed",
    "image",
    "use",
    "style",
    "a",
    "animate",
    "set",
    "handler",
}


def _fb_normalize_icon_name(stem: str) -> str:
    return str(stem or "").strip().lower()


def _fb_is_valid_icon_name(name: str) -> bool:
    return bool(_ICON_NAME_RE.match(name))


def _fb_local_tag(tag: str) -> str:
    if not isinstance(tag, str):
        return ""
    if "}" in tag:
        return tag.rsplit("}", 1)[-1].lower()
    return tag.lower()


def _fb_parse_float(raw: Any) -> Optional[float]:
    if raw is None:
        return None
    s = str(raw).strip()
    if not s:
        return None
    if s.endswith("px"):
        s = s[:-2].strip()
    try:
        val = float(s)
    except ValueError:
        return None
    if not math.isfinite(val):
        return None
    return val


def _fb_fmt_num(val: float) -> str:
    if abs(val - round(val)) < 1e-6:
        return str(int(round(val)))
    return f"{val:.4f}".rstrip("0").rstrip(".")


def _fb_parse_svg_icon_file(path: Path) -> dict[str, Any]:
    svg_text = path.read_text(encoding="utf-8")
    label = path.name
    if not isinstance(svg_text, str) or not svg_text.strip():
        raise ValueError(f"{label}: SVG file is empty.")
    if len(svg_text.encode("utf-8")) > _MAX_ICON_FILE_BYTES:
        raise ValueError(f"{label}: SVG exceeds maximum size of {_MAX_ICON_FILE_BYTES // 1024} KB.")
    if _FORBIDDEN_XML_RE.search(svg_text):
        raise ValueError(f"{label}: DOCTYPE/ENTITY declarations are not allowed in pack icons.")
    try:
        root = ET.fromstring(svg_text)
    except ET.ParseError as exc:
        raise ValueError(f"{label}: invalid XML ({exc}).") from exc
    if _fb_local_tag(root.tag) != "svg":
        raise ValueError(f"{label}: root element must be <svg>.")

    def check_attrs(elem: ET.Element) -> None:
        for raw_k in elem.attrib:
            k = _fb_local_tag(raw_k)
            if k.startswith("on"):
                raise ValueError(f"{label}: forbidden event attribute '{raw_k}'.")
            if k in ("href", "xlink:href"):
                raise ValueError(f"{label}: forbidden link attribute '{raw_k}'.")

    check_attrs(root)

    vb = root.attrib.get("viewBox") or root.attrib.get("viewbox")
    min_x, min_y, vw, vh = 0.0, 0.0, 24.0, 24.0
    if vb:
        parts = re.split(r"[\s,]+", vb.strip())
        if len(parts) == 4:
            nums = [_fb_parse_float(p) for p in parts]
            if all(n is not None for n in nums):
                mx, my, w, h = nums  # type: ignore[misc]
                if w > 0 and h > 0:
                    min_x, min_y, vw, vh = mx, my, w, h
    else:
        w = _fb_parse_float(root.attrib.get("width"))
        h = _fb_parse_float(root.attrib.get("height"))
        if w and h and w > 0 and h > 0:
            vw, vh = w, h

    stroke = str(root.attrib.get("stroke", "")).strip().lower()
    fill = str(root.attrib.get("fill", "")).strip().lower()
    filled = stroke == "none" and bool(fill) and fill != "none"

    shapes: list[dict[str, str]] = []

    def extract_shape(tag: str, elem: ET.Element) -> dict[str, str]:
        shape: dict[str, str] = {"tag": tag}
        if tag == "path":
            d = str(elem.attrib.get("d") or "").strip()
            if not d:
                raise ValueError(f"{label}: <path> missing 'd' attribute.")
            if not _SAFE_PATH_D_RE.match(d):
                raise ValueError(f"{label}: <path> contains unsupported characters in 'd'.")
            shape["d"] = d
        elif tag == "circle":
            cx = _fb_parse_float(elem.attrib.get("cx", "0"))
            cy = _fb_parse_float(elem.attrib.get("cy", "0"))
            r = _fb_parse_float(elem.attrib.get("r"))
            if cx is None or cy is None or r is None or r < 0:
                raise ValueError(f"{label}: <circle> requires valid numeric cx, cy, r.")
            shape.update({"cx": _fb_fmt_num(cx), "cy": _fb_fmt_num(cy), "r": _fb_fmt_num(r)})
        elif tag == "ellipse":
            cx = _fb_parse_float(elem.attrib.get("cx", "0"))
            cy = _fb_parse_float(elem.attrib.get("cy", "0"))
            rx = _fb_parse_float(elem.attrib.get("rx"))
            ry = _fb_parse_float(elem.attrib.get("ry"))
            if cx is None or cy is None or rx is None or ry is None or rx < 0 or ry < 0:
                raise ValueError(f"{label}: <ellipse> requires valid numeric cx, cy, rx, ry.")
            shape.update(
                {"cx": _fb_fmt_num(cx), "cy": _fb_fmt_num(cy), "rx": _fb_fmt_num(rx), "ry": _fb_fmt_num(ry)}
            )
        elif tag == "rect":
            x = _fb_parse_float(elem.attrib.get("x", "0"))
            y = _fb_parse_float(elem.attrib.get("y", "0"))
            w = _fb_parse_float(elem.attrib.get("width"))
            h = _fb_parse_float(elem.attrib.get("height"))
            if x is None or y is None or w is None or h is None or w < 0 or h < 0:
                raise ValueError(f"{label}: <rect> requires valid numeric width and height.")
            shape.update(
                {"x": _fb_fmt_num(x), "y": _fb_fmt_num(y), "width": _fb_fmt_num(w), "height": _fb_fmt_num(h)}
            )
            rx = _fb_parse_float(elem.attrib.get("rx"))
            ry = _fb_parse_float(elem.attrib.get("ry"))
            if rx is not None and rx >= 0:
                shape["rx"] = _fb_fmt_num(rx)
            if ry is not None and ry >= 0:
                shape["ry"] = _fb_fmt_num(ry)
        elif tag == "line":
            x1 = _fb_parse_float(elem.attrib.get("x1"))
            y1 = _fb_parse_float(elem.attrib.get("y1"))
            x2 = _fb_parse_float(elem.attrib.get("x2"))
            y2 = _fb_parse_float(elem.attrib.get("y2"))
            if None in (x1, y1, x2, y2):
                raise ValueError(f"{label}: <line> requires valid numeric x1, y1, x2, y2.")
            shape.update(
                {
                    "x1": _fb_fmt_num(x1),  # type: ignore[arg-type]
                    "y1": _fb_fmt_num(y1),  # type: ignore[arg-type]
                    "x2": _fb_fmt_num(x2),  # type: ignore[arg-type]
                    "y2": _fb_fmt_num(y2),  # type: ignore[arg-type]
                }
            )
        elif tag in ("polyline", "polygon"):
            pts = str(elem.attrib.get("points") or "").strip()
            if not pts or not _SAFE_POINTS_RE.match(pts):
                raise ValueError(f"{label}: <{tag}> requires valid numeric 'points'.")
            shape["points"] = pts
        return shape

    def walk(node: ET.Element) -> None:
        for child in node:
            tag = _fb_local_tag(child.tag)
            if tag in _FORBIDDEN_SVG_TAGS:
                raise ValueError(f"{label}: forbidden SVG element <{tag}>.")
            check_attrs(child)
            if tag in _IGNORED_METADATA_TAGS:
                continue
            if tag == "g":
                walk(child)
                continue
            if tag in _ALLOWED_PRIMITIVES:
                if len(shapes) >= _MAX_ICON_SHAPES:
                    raise ValueError(f"{label}: exceeds maximum of {_MAX_ICON_SHAPES} vector shapes.")
                shapes.append(extract_shape(tag, child))

    walk(root)
    if not shapes:
        raise ValueError(
            f"{label}: no supported vector primitives found "
            "(allowed: path, circle, ellipse, rect, line, polyline, polygon)."
        )
    return {
        "viewBox": [_fb_fmt_num(min_x), _fb_fmt_num(min_y), _fb_fmt_num(vw), _fb_fmt_num(vh)],
        "filled": filled,
        "shapes": shapes,
    }


def _fb_is_number(val: Any) -> bool:
    return isinstance(val, (int, float)) and not isinstance(val, bool)


def _fb_is_valid_ring(val: Any) -> bool:
    return isinstance(val, int) and not isinstance(val, bool) and _MIN_RING <= val <= _MAX_RING


def _fb_is_empty_unlock_rule(rule: Any) -> bool:
    if rule is None:
        return True
    if isinstance(rule, dict):
        if len(rule) == 0:
            return True
        if "all_of" in rule and isinstance(rule["all_of"], list) and len(rule["all_of"]) == 0:
            return True
        if "any_of" in rule and isinstance(rule["any_of"], list) and len(rule["any_of"]) == 0:
            return True
    return False


def _fb_get_quiz_schema_version(quiz: Optional[dict[str, Any]]) -> Optional[int]:
    if not isinstance(quiz, dict):
        return None
    if quiz.get("schema_version") == 2 or "skill_checks" in quiz:
        return 2
    return 1


def _fb_get_quiz_covered_skill_ids(quiz: Optional[dict[str, Any]]) -> set[str]:
    if not isinstance(quiz, dict):
        return set()
    covered: set[str] = set()
    if _fb_get_quiz_schema_version(quiz) == 2:
        for sc in quiz.get("skill_checks") or []:
            if isinstance(sc, dict) and sc.get("skill_id"):
                qs = sc.get("questions")
                if isinstance(qs, list) and len(qs) > 0:
                    covered.add(str(sc["skill_id"]))
    else:
        for q in quiz.get("questions") or []:
            if isinstance(q, dict) and q.get("skill_id"):
                covered.add(str(q["skill_id"]))
    return covered


def _fb_normalize_pack_deps(raw_list: Any) -> list[dict[str, str]]:
    if not isinstance(raw_list, list):
        return []
    out: list[dict[str, str]] = []
    seen: set[str] = set()
    for item in raw_list:
        if isinstance(item, str):
            pid = item.strip()
            if pid and pid not in seen:
                seen.add(pid)
                out.append({"id": pid, "source_repo": "", "source_branch": "main", "source_path": ""})
        elif isinstance(item, dict):
            pid = str(item.get("id") or "").strip()
            if pid and pid not in seen:
                seen.add(pid)
                out.append(
                    {
                        "id": pid,
                        "source_repo": str(item.get("source_repo") or "").strip(),
                        "source_branch": str(item.get("source_branch") or "main").strip() or "main",
                        "source_path": str(item.get("source_path") or "").strip(),
                    }
                )
    return out


def _fb_compute_trees(packs: dict[str, dict[str, Any]], domains: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    enabled = [pid for pid, p in packs.items() if not p.get("disabled") and pid != "local-custom"]
    if not enabled:
        return []
    parent = {pid: pid for pid in enabled}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: str, b: str) -> None:
        if a in parent and b in parent:
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[rb] = ra

    by_tid: dict[str, list[str]] = {}
    for pid in enabled:
        tid = str(packs[pid].get("tree_id") or "").strip()
        if tid:
            by_tid.setdefault(tid, []).append(pid)
    for grp in by_tid.values():
        for other in grp[1:]:
            union(grp[0], other)

    for pid in enabled:
        for dep in _fb_normalize_pack_deps(packs[pid].get("requires")):
            if dep["id"] in parent:
                union(pid, dep["id"])

    comps: dict[str, list[str]] = {}
    for pid in enabled:
        comps.setdefault(find(pid), []).append(pid)

    trees: list[dict[str, Any]] = []
    for member_pids in comps.values():
        member_pids.sort()
        tid = next((str(packs[p].get("tree_id") or "").strip() for p in member_pids if str(packs[p].get("tree_id") or "").strip()), member_pids[0])
        tname = next((str(packs[p].get("tree_name") or "").strip() for p in member_pids if str(packs[p].get("tree_name") or "").strip()), str(packs[member_pids[0]].get("name") or tid))
        member_set = set(member_pids)
        dom_ids = [did for did, dom in domains.items() if str(dom.get("pack_id") or "") in member_set]
        if not dom_ids:
            continue
        trees.append(
            {
                "id": tid,
                "name": tname,
                "pack_ids": member_pids,
                "domain_ids": dom_ids,
                "domain_count": len(dom_ids),
            }
        )
    trees.sort(key=lambda t: (0 if t["id"] == "life-curriculum" else 1, t["name"].lower(), t["id"]))
    return trees


def _fb_load_catalog(
    _conn: Any,
    packs_dir: Optional[Path] = None,
    include_disabled: bool = True,
) -> dict[str, Any]:
    base = Path(packs_dir) if packs_dir is not None else DEFAULT_PACKS_DIR
    packs: dict[str, dict[str, Any]] = {}
    domains: dict[str, dict[str, Any]] = {}
    skills: dict[str, dict[str, Any]] = {}
    quizzes: dict[str, dict[str, Any]] = {}
    icons: dict[str, dict[str, Any]] = {}
    warnings: list[dict[str, Any]] = []

    if not base.is_dir():
        return {
            "packs": packs,
            "domains": domains,
            "skills": skills,
            "quizzes": quizzes,
            "icons": icons,
            "trees": [],
            "warnings": warnings,
        }

    pdirs = sorted(
        (p for p in base.iterdir() if p.is_dir() and not p.name.startswith(".") and (p / "pack.json").is_file()),
        key=lambda p: (2 if p.name == "local-custom" else 1, p.name),
    )

    seen_domains: dict[str, str] = {}
    seen_quizzes: dict[str, str] = {}
    seen_skills: dict[str, str] = {}

    for pdir in pdirs:
        try:
            pack_raw = json.loads((pdir / "pack.json").read_text(encoding="utf-8"))
            if not isinstance(pack_raw, dict):
                raise ValueError("pack.json must be a JSON object.")
            pack_id = str(pack_raw.get("id") or pdir.name)

            staged_domains: list[tuple[str, dict[str, Any]]] = []
            staged_quizzes: list[tuple[str, dict[str, Any]]] = []
            staged_skills: list[tuple[str, str, dict[str, Any]]] = []
            staged_icons: dict[str, dict[str, Any]] = {}
            staged_icon_errors: list[str] = []
            staged_dids: set[str] = set()
            staged_qids: set[str] = set()
            staged_sids: set[str] = set()
            pack_warnings: list[dict[str, Any]] = []

            domains_root = pdir / "domains"
            if domains_root.is_dir():
                for ddir in sorted(domains_root.iterdir()):
                    if not ddir.is_dir() or ddir.name.startswith("."):
                        continue
                    dfile = ddir / "domain.json"
                    if dfile.is_file():
                        d_raw = json.loads(dfile.read_text(encoding="utf-8"))
                        if not isinstance(d_raw, dict):
                            raise ValueError(f"{dfile.name} must be a JSON object.")
                        did = str(d_raw.get("id") or ddir.name)
                        if did in seen_domains or did in staged_dids:
                            pack_warnings.append(
                                {
                                    "code": "domain_id_collision",
                                    "pack_id": pack_id,
                                    "entity_id": did,
                                    "message": f"Pack '{pack_id}' skipped duplicate domain '{did}' (already defined by '{seen_domains.get(did, pack_id)}').",
                                }
                            )
                        else:
                            staged_dids.add(did)
                            staged_domains.append((did, d_raw))

                    qfile = ddir / "quiz.json"
                    if qfile.is_file():
                        q_raw = json.loads(qfile.read_text(encoding="utf-8"))
                        if not isinstance(q_raw, dict):
                            raise ValueError(f"{qfile.name} must be a JSON object.")
                        qdid = str(q_raw.get("domain_id") or ddir.name)
                        if qdid in seen_quizzes or qdid in staged_qids:
                            pack_warnings.append(
                                {
                                    "code": "quiz_id_collision",
                                    "pack_id": pack_id,
                                    "entity_id": qdid,
                                    "message": f"Pack '{pack_id}' skipped duplicate quiz for domain '{qdid}'.",
                                }
                            )
                        else:
                            staged_qids.add(qdid)
                            staged_quizzes.append((qdid, q_raw))

                    sdir = ddir / "skills"
                    if sdir.is_dir():
                        for sfile in sorted(sdir.glob("*.json")):
                            if sfile.name.startswith("."):
                                continue
                            s_raw = json.loads(sfile.read_text(encoding="utf-8"))
                            if not isinstance(s_raw, dict):
                                raise ValueError(f"{sfile.name} must be a JSON object.")
                            sid = str(s_raw.get("id") or f"{ddir.name}.{sfile.stem}")
                            if sid in seen_skills or sid in staged_sids:
                                pack_warnings.append(
                                    {
                                        "code": "skill_id_collision",
                                        "pack_id": pack_id,
                                        "entity_id": sid,
                                        "message": f"Pack '{pack_id}' skipped duplicate skill '{sid}'.",
                                    }
                                )
                                continue
                            sdid = str(s_raw.get("domain_id") or ddir.name)
                            staged_sids.add(sid)
                            staged_skills.append((sid, sdid, s_raw))

            icons_root = pdir / "icons"
            if icons_root.is_dir():
                for ifile in sorted(icons_root.glob("*.svg")):
                    if ifile.name.startswith(".") or not ifile.is_file():
                        continue
                    ikey = _fb_normalize_icon_name(ifile.stem)
                    if not _fb_is_valid_icon_name(ikey):
                        msg = f"Pack '{pack_id}' icon '{ifile.name}': invalid icon filename."
                        staged_icon_errors.append(msg)
                        pack_warnings.append({"code": "invalid_pack_icon", "pack_id": pack_id, "entity_id": ifile.name, "message": msg})
                        continue
                    try:
                        staged_icons[ikey] = _fb_parse_svg_icon_file(ifile)
                    except (OSError, ValueError) as exc:
                        msg = f"Pack '{pack_id}' icon '{ifile.name}': {exc}"
                        staged_icon_errors.append(msg)
                        pack_warnings.append({"code": "invalid_pack_icon", "pack_id": pack_id, "entity_id": ifile.name, "message": msg})
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            warnings.append({"code": "pack_load_error", "pack_id": pdir.name, "entity_id": pdir.name, "message": f"Skipped malformed pack '{pdir.name}': {exc}"})
            continue

        default_disabled = bool(pack_raw.get("default_disabled", False))
        for did, d_raw in staged_domains:
            seen_domains[did] = pack_id
            dm = copy.deepcopy(d_raw)
            dm["id"] = did
            dm["pack_id"] = pack_id
            dm["disabled"] = default_disabled
            domains[did] = dm
        for qdid, q_raw in staged_quizzes:
            seen_quizzes[qdid] = pack_id
            qm = copy.deepcopy(q_raw)
            qm["domain_id"] = qdid
            qm["pack_id"] = pack_id
            quizzes[qdid] = qm
        for sid, sdid, s_raw in staged_skills:
            seen_skills[sid] = pack_id
            sm = copy.deepcopy(s_raw)
            sm["id"] = sid
            sm["domain_id"] = str(sm.get("domain_id") or sdid)
            if "skill_type" not in sm or sm["skill_type"] is None:
                sm["skill_type"] = "capability"
            if "resources" not in sm or sm["resources"] is None:
                sm["resources"] = []
            sm["pack_id"] = pack_id
            sm["disabled"] = default_disabled
            skills[sid] = sm
        icons.update(staged_icons)
        warnings.extend(pack_warnings)

        pe = copy.deepcopy(pack_raw)
        pe["id"] = pack_id
        pe["pack_id"] = pack_id
        pe["dir_name"] = pdir.name
        pe["disabled"] = default_disabled
        pe["requires"] = _fb_normalize_pack_deps(pack_raw.get("requires"))
        pe["recommends"] = _fb_normalize_pack_deps(pack_raw.get("recommends"))
        pe["icon_errors"] = staged_icon_errors
        packs[pack_id] = pe

    if not include_disabled:
        packs = {k: v for k, v in packs.items() if not v.get("disabled")}
        domains = {k: v for k, v in domains.items() if not v.get("disabled")}
        skills = {k: v for k, v in skills.items() if not v.get("disabled") and v.get("domain_id") in domains}
        quizzes = {k: v for k, v in quizzes.items() if k in domains}

    trees = _fb_compute_trees(packs, domains)
    return {
        "packs": packs,
        "domains": domains,
        "skills": skills,
        "quizzes": quizzes,
        "icons": icons,
        "trees": trees,
        "warnings": warnings,
    }


def _fb_select_ring_domains(
    domains: dict[str, dict[str, Any]],
    ring: int,
    core_only: bool,
    has_core: bool,
    pack_id: Optional[str] = None,
) -> list[dict[str, Any]]:
    target_pack = str(pack_id).strip() if isinstance(pack_id, str) and pack_id.strip() else None
    use_core = (target_pack is None) and bool(core_only) and has_core
    out = []
    for dom in domains.values():
        if dom.get("ring") != ring:
            continue
        if target_pack is not None and dom.get("pack_id") != target_pack:
            continue
        if use_core and dom.get("pack_id") != "core":
            continue
        out.append(dom)
    return out


def _fb_validate_catalog(catalog: dict[str, Any], strict_v2: bool = True) -> list[str]:
    errors: list[str] = []
    packs = catalog.get("packs") or {}
    domains = catalog.get("domains") or {}
    skills = catalog.get("skills") or {}
    quizzes = catalog.get("quizzes") or {}
    has_core = any(isinstance(d, dict) and d.get("pack_id") == "core" for d in domains.values())

    for pid, pack in packs.items():
        if not isinstance(pack, dict):
            errors.append(f"pack '{pid}': must be an object.")
            continue
        for field in ("id", "name", "version"):
            val = pack.get(field)
            if not isinstance(val, str) or not val.strip():
                errors.append(f"pack '{pid}': missing or empty required field '{field}'.")
        if pack.get("id") and pack.get("id") != pid:
            errors.append(f"pack '{pid}': id '{pack.get('id')}' does not match catalog key '{pid}'.")
        for ierr in pack.get("icon_errors") or []:
            errors.append(str(ierr))

    dom_counts = {did: 0 for did in domains}
    for sk in skills.values():
        if isinstance(sk, dict) and sk.get("domain_id") in dom_counts:
            dom_counts[sk["domain_id"]] += 1

    def val_rule(rule: Any, ctx: str, depth: int = 0) -> None:
        if depth > _MAX_RULE_DEPTH:
            errors.append(f"{ctx}: unlock_rules nesting exceeds maximum depth.")
            return
        if rule is None:
            return
        if not isinstance(rule, dict):
            errors.append(f"{ctx}: unlock_rules must be an object or null.")
            return
        if len(rule) == 0:
            return
        if "all_of" in rule:
            if len(rule) > 1:
                errors.append(f"{ctx}: 'all_of' rule must not mix extra keys.")
            if not isinstance(rule["all_of"], list):
                errors.append(f"{ctx}: 'all_of' must be a list.")
                return
            for i, ch in enumerate(rule["all_of"]):
                val_rule(ch, f"{ctx}.all_of[{i}]", depth + 1)
            return
        if "any_of" in rule:
            if len(rule) > 1:
                errors.append(f"{ctx}: 'any_of' rule must not mix extra keys.")
            if not isinstance(rule["any_of"], list):
                errors.append(f"{ctx}: 'any_of' must be a list.")
                return
            for i, ch in enumerate(rule["any_of"]):
                val_rule(ch, f"{ctx}.any_of[{i}]", depth + 1)
            return
        rtype = rule.get("type")
        soft_val = rule.get("soft")
        if soft_val is not None and not isinstance(soft_val, bool):
            errors.append(f"{ctx}: 'soft' must be a boolean when present (got {soft_val!r}).")
        is_soft = bool(soft_val)
        if rtype == "skill_min":
            sid = rule.get("skill_id")
            ml = rule.get("min_level")
            if not isinstance(sid, str) or not sid.strip():
                errors.append(f"{ctx}: skill_min requires non-empty 'skill_id'.")
            elif sid not in skills and not is_soft:
                errors.append(f"{ctx}: dangling skill_id '{sid}' in skill_min.")
            if not _fb_is_number(ml) or float(ml) not in _VALID_HALF_STEPS:
                errors.append(f"{ctx}: skill_min 'min_level' must be a half-step in 0.5..4.0 (got {ml!r}).")
        elif rtype == "domain_count":
            did = rule.get("domain_id")
            ml = rule.get("min_level")
            cnt = rule.get("count")
            if not isinstance(did, str) or not did.strip():
                errors.append(f"{ctx}: domain_count requires non-empty 'domain_id'.")
            elif did not in domains and not is_soft:
                errors.append(f"{ctx}: dangling domain_id '{did}' in domain_count.")
            if not _fb_is_number(ml) or float(ml) not in _VALID_HALF_STEPS:
                errors.append(f"{ctx}: domain_count 'min_level' must be a half-step in 0.5..4.0 (got {ml!r}).")
            if isinstance(cnt, bool) or not isinstance(cnt, int) or cnt < 1:
                errors.append(f"{ctx}: domain_count 'count' must be a positive integer.")
            elif isinstance(did, str) and did in domains and cnt > dom_counts.get(did, 0):
                errors.append(f"{ctx}: domain_count count={cnt} exceeds skill count in '{did}'.")
        elif rtype == "domain_unlocked":
            did = rule.get("domain_id")
            if not isinstance(did, str) or not did.strip():
                errors.append(f"{ctx}: domain_unlocked requires non-empty 'domain_id'.")
            elif did not in domains and not is_soft:
                errors.append(f"{ctx}: dangling domain_id '{did}' in domain_unlocked.")
        elif rtype == "ring_breadth":
            rv = rule.get("ring")
            ml = rule.get("min_level")
            cpd = rule.get("count_per_domain")
            co = rule.get("core_only", True)
            p_id = rule.get("pack_id")
            if not _fb_is_valid_ring(rv):
                errors.append(f"{ctx}: ring_breadth 'ring' must be an integer 1..20 (got {rv!r}).")
            if not _fb_is_number(ml) or float(ml) not in _VALID_HALF_STEPS:
                errors.append(f"{ctx}: ring_breadth 'min_level' must be a half-step in 0.5..4.0 (got {ml!r}).")
            if isinstance(cpd, bool) or not isinstance(cpd, int) or cpd < 1:
                errors.append(f"{ctx}: ring_breadth 'count_per_domain' must be >= 1 (got {cpd!r}).")
            if co is not None and not isinstance(co, bool):
                errors.append(f"{ctx}: ring_breadth 'core_only' must be a boolean.")
            if p_id is not None and (not isinstance(p_id, str) or not p_id.strip()):
                errors.append(f"{ctx}: ring_breadth 'pack_id' must be a non-empty string when present.")
        else:
            errors.append(f"{ctx}: unknown unlock rule {rule!r}.")

    for did, dom in domains.items():
        for field in ("id", "name", "short_name", "description"):
            val = dom.get(field)
            if not isinstance(val, str) or not val.strip():
                errors.append(f"domain '{did}': missing or empty required field '{field}'.")
        if dom.get("id") and dom.get("id") != did:
            errors.append(f"domain '{did}': id '{dom.get('id')}' does not match key '{did}'.")
        if not _fb_is_valid_ring(dom.get("ring")):
            errors.append(f"domain '{did}': invalid 'ring' {dom.get('ring')!r}.")
        if not _fb_is_number(dom.get("order")):
            errors.append(f"domain '{did}': 'order' must be a number.")
        val_rule(dom.get("unlock_rules"), f"domain '{did}'")

    for sid, sk in skills.items():
        for field in ("id", "domain_id", "name", "summary"):
            val = sk.get(field)
            if not isinstance(val, str) or not val.strip():
                errors.append(f"skill '{sid}': missing or empty required field '{field}'.")
        if sk.get("id") and sk.get("id") != sid:
            errors.append(f"skill '{sid}': id '{sk.get('id')}' does not match key '{sid}'.")
        did = sk.get("domain_id")
        if isinstance(did, str) and did and did not in domains:
            errors.append(f"skill '{sid}': dangling domain_id '{did}'.")
        if not _fb_is_number(sk.get("order")):
            errors.append(f"skill '{sid}': 'order' must be a number.")

        st = sk.get("skill_type")
        if st is not None and (not isinstance(st, str) or st not in _VALID_SKILL_TYPES):
            errors.append(f"skill '{sid}': 'skill_type' must be 'capability' or 'habit' (got {st!r}).")
        dom_obj = domains.get(did) if isinstance(did, str) else None
        if isinstance(dom_obj, dict) and dom_obj.get("ring") == 1 and _fb_is_empty_unlock_rule(sk.get("unlock_rules")) and st == "habit":
            errors.append(f"skill '{sid}': Ring 1 Day-1 root skill cannot have skill_type='habit'.")

        resources = sk.get("resources")
        if resources is not None:
            if not isinstance(resources, list):
                errors.append(f"skill '{sid}': 'resources' must be a list.")
            else:
                for idx, res in enumerate(resources):
                    rl = f"skill '{sid}'.resources[{idx}]"
                    if not isinstance(res, dict):
                        errors.append(f"{rl}: must be an object.")
                        continue
                    for req_s in ("title", "author_or_source", "duration_or_scope", "notes"):
                        v = res.get(req_s)
                        if not isinstance(v, str) or not v.strip():
                            errors.append(f"{rl}: missing or empty '{req_s}'.")
                    rt = res.get("type")
                    if not isinstance(rt, str) or rt not in _VALID_RESOURCE_TYPES:
                        errors.append(f"{rl}: invalid 'type' {rt!r}.")
                    ab = res.get("age_band")
                    if not isinstance(ab, str) or ab not in _VALID_LC_AGE_BANDS:
                        errors.append(f"{rl}: invalid 'age_band' {ab!r}.")
                    cov = res.get("covers_levels")
                    if not isinstance(cov, list) or not cov or any(not isinstance(x, str) or x not in _VALID_RESOURCE_LEVELS for x in cov):
                        errors.append(f"{rl}: invalid 'covers_levels' {cov!r}.")
                    url = res.get("url")
                    if rt != "book" and (not isinstance(url, str) or not url.strip()):
                        errors.append(f"{rl}: 'url' is required when type is {rt!r}.")
                    if url is not None:
                        if not isinstance(url, str):
                            errors.append(f"{rl}: 'url' must be a string.")
                        elif url.strip():
                            cu = url.strip()
                            pu = urllib.parse.urlparse(cu)
                            if pu.scheme != "https" or not pu.netloc or any(ch.isspace() for ch in cu):
                                errors.append(f"{rl}: 'url' must be valid https:// URL (got {url!r}).")
                    if res.get("isbn") is not None and not isinstance(res.get("isbn"), str):
                        errors.append(f"{rl}: 'isbn' must be a string.")
                    if res.get("co_review_recommended") is not None and not isinstance(res.get("co_review_recommended"), bool):
                        errors.append(f"{rl}: 'co_review_recommended' must be a boolean.")

        scale = sk.get("scale")
        if not isinstance(scale, dict) or set(scale.keys()) != _VALID_SCALE_KEYS:
            errors.append(f"skill '{sid}': scale must have exact keys ['2.0', '3.0', '4.0'].")
        else:
            for lvl in ("2.0", "3.0", "4.0"):
                lo = scale.get(lvl)
                if not isinstance(lo, dict):
                    errors.append(f"skill '{sid}': scale['{lvl}'] must be an object.")
                    continue
                if not isinstance(lo.get("label"), str) or not lo["label"].strip():
                    errors.append(f"skill '{sid}': scale['{lvl}'].label must be non-empty.")
                crits = lo.get("criteria")
                if not isinstance(crits, list) or not crits:
                    errors.append(f"skill '{sid}': scale['{lvl}'].criteria must be non-empty list.")
                else:
                    for ci, c in enumerate(crits):
                        if not isinstance(c, str) or not c.strip():
                            errors.append(f"skill '{sid}': scale['{lvl}'].criteria[{ci}] must be non-empty string.")

        val_rule(sk.get("unlock_rules"), f"skill '{sid}'")

    for q_did, quiz in quizzes.items():
        did = quiz.get("domain_id")
        if not isinstance(did, str) or not did.strip() or did not in domains:
            errors.append(f"quiz '{q_did}': missing or dangling domain_id '{did}'.")
        if not isinstance(quiz.get("title"), str) or not quiz["title"].strip():
            errors.append(f"quiz '{q_did}': missing or empty 'title'.")
        if _fb_get_quiz_schema_version(quiz) != 2:
            if strict_v2:
                errors.append(f"quiz '{q_did}': legacy v1 quiz schema not allowed under strict_v2.")
            continue

        sv = quiz.get("schema_version")
        if isinstance(sv, bool) or sv != 2:
            errors.append(f"quiz '{q_did}': schema_version must be integer 2.")
        ml = quiz.get("max_level")
        if not _fb_is_number(ml) or float(ml) > 2.0 or float(ml) not in _VALID_QUIZ_V2_MAX_LEVELS:
            errors.append(f"quiz '{q_did}': max_level must be half-step <= 2.0 (got {ml!r}).")
        scs = quiz.get("skill_checks")
        if not isinstance(scs, list) or not scs:
            errors.append(f"quiz '{q_did}': skill_checks must be a non-empty list.")
            continue

        seen_sids: set[str] = set()
        seen_qids: set[str] = set()
        for sidx, sc in enumerate(scs):
            scl = f"quiz '{q_did}'.skill_checks[{sidx}]"
            if not isinstance(sc, dict):
                errors.append(f"{scl}: must be an object.")
                continue
            sc_sid = sc.get("skill_id")
            valid_sk = False
            if not isinstance(sc_sid, str) or not sc_sid.strip():
                errors.append(f"{scl}: missing skill_id.")
            elif sc_sid not in skills:
                errors.append(f"{scl}: dangling skill_id '{sc_sid}'.")
            elif isinstance(did, str) and skills[sc_sid].get("domain_id") != did:
                errors.append(f"{scl}: skill_id '{sc_sid}' belongs to '{skills[sc_sid].get('domain_id')}', not '{did}'.")
            elif sc_sid in seen_sids:
                errors.append(f"{scl}: duplicate skill_id '{sc_sid}'.")
            else:
                seen_sids.add(sc_sid)
                valid_sk = True

            crit_count: Optional[int] = None
            if valid_sk:
                s2 = (skills[sc_sid].get("scale") or {}).get("2.0") or {}
                if isinstance(s2.get("criteria"), list):
                    crit_count = len(s2["criteria"])

            qs = sc.get("questions")
            if not isinstance(qs, list) or not qs:
                errors.append(f"{scl}: questions must be a non-empty list.")
                continue
            if crit_count is not None and crit_count == 4 and len(qs) != 4:
                errors.append(f"{scl}: skill '{sc_sid}' has 4 criteria at 2.0 and requires 4 questions (got {len(qs)}).")
            elif crit_count is not None and crit_count > 4 and len(qs) < crit_count:
                errors.append(f"{scl}: skill '{sc_sid}' requires at least {crit_count} questions (got {len(qs)}).")
            elif (crit_count is None or crit_count < 4) and not (3 <= len(qs) <= 4):
                errors.append(f"{scl}: must have 3-4 questions per skill (got {len(qs)}).")

            covered_crit: set[int] = set()
            for qidx, q in enumerate(qs):
                ql = f"{scl}.questions[{qidx}]"
                if not isinstance(q, dict):
                    errors.append(f"{ql}: must be an object.")
                    continue
                qid = q.get("id")
                if not isinstance(qid, str) or not qid.strip():
                    errors.append(f"{ql}: missing 'id'.")
                elif qid in seen_qids:
                    errors.append(f"{ql}: duplicate question id '{qid}'.")
                else:
                    seen_qids.add(qid)
                if not isinstance(q.get("prompt"), str) or not q["prompt"].strip():
                    errors.append(f"{ql}: missing 'prompt'.")
                if not isinstance(q.get("explanation"), str) or not q["explanation"].strip():
                    errors.append(f"{ql}: missing 'explanation'.")
                ci = q.get("criterion_index")
                if isinstance(ci, bool) or not isinstance(ci, int) or ci < 0:
                    errors.append(f"{ql}: 'criterion_index' must be a non-negative integer.")
                elif crit_count is not None:
                    if ci >= crit_count:
                        errors.append(f"{ql}: 'criterion_index' {ci} out of range (len={crit_count}).")
                    else:
                        covered_crit.add(ci)
                if q.get("critical_safety") is not None and not isinstance(q.get("critical_safety"), bool):
                    errors.append(f"{ql}: 'critical_safety' must be a boolean.")
                opts = q.get("options")
                if not isinstance(opts, list) or not opts:
                    errors.append(f"{ql}: 'options' must be a non-empty list.")
                    continue
                c_cnt = u_cnt = nu_cnt = 0
                seen_oids: set[str] = set()
                for oidx, opt in enumerate(opts):
                    ol = f"{ql}.options[{oidx}]"
                    if not isinstance(opt, dict):
                        errors.append(f"{ol}: must be an object.")
                        continue
                    oid = opt.get("id")
                    if not isinstance(oid, str) or not oid.strip():
                        errors.append(f"{ol}: missing option 'id'.")
                    elif oid.strip() in seen_oids:
                        errors.append(f"{ol}: duplicate option id '{oid.strip()}'.")
                    else:
                        seen_oids.add(oid.strip())
                    if not isinstance(opt.get("label"), str) or not opt["label"].strip():
                        errors.append(f"{ol}: missing option 'label'.")
                    ic = opt.get("correct")
                    if not isinstance(ic, bool):
                        errors.append(f"{ol}: 'correct' must be a boolean.")
                    elif ic:
                        c_cnt += 1
                    iu = opt.get("is_unsure")
                    if iu is not None and not isinstance(iu, bool):
                        errors.append(f"{ol}: 'is_unsure' must be a boolean.")
                    if iu is True:
                        u_cnt += 1
                        if ic is True:
                            errors.append(f"{ol}: 'is_unsure: true' option cannot also be 'correct: true'.")
                    else:
                        nu_cnt += 1
                if c_cnt != 1:
                    errors.append(f"{ql}: must have exactly 1 correct option (got {c_cnt}).")
                if u_cnt != 1:
                    errors.append(f"{ql}: must have exactly 1 is_unsure option (got {u_cnt}).")
                if not (3 <= nu_cnt <= 4):
                    errors.append(f"{ql}: must have 3-4 non-unsure options (got {nu_cnt}).")

            if valid_sk and crit_count and crit_count > 0:
                missing_c = sorted(set(range(crit_count)) - covered_crit)
                if missing_c:
                    errors.append(f"{scl}: skill '{sc_sid}' missing questions for 2.0 criteria indices {missing_c}.")

        if isinstance(did, str) and did in domains:
            dom_sids = {sid for sid, sk in skills.items() if sk.get("domain_id") == did and not sk.get("disabled")}
            missing_s = sorted(dom_sids - seen_sids)
            if missing_s:
                errors.append(f"quiz '{q_did}': missing skills in domain '{did}': {missing_s}.")

    # Cycle detection
    def collect_deps(rule: Any, depth: int = 0) -> list[tuple[str, str]]:
        if depth > _MAX_RULE_DEPTH or not isinstance(rule, dict):
            return []
        out: list[tuple[str, str]] = []
        for k in ("all_of", "any_of"):
            if isinstance(rule.get(k), list):
                for ch in rule[k]:
                    out.extend(collect_deps(ch, depth + 1))
        rt = rule.get("type")
        if rt == "skill_min" and rule.get("skill_id"):
            out.append(("skill", str(rule["skill_id"])))
        elif rt in ("domain_count", "domain_unlocked") and rule.get("domain_id"):
            out.append(("domain", str(rule["domain_id"])))
        elif rt == "ring_breadth" and _fb_is_valid_ring(rule.get("ring")):
            co = True if rule.get("core_only", True) is None else bool(rule.get("core_only", True))
            p_id = rule.get("pack_id") if isinstance(rule.get("pack_id"), str) else None
            for d in _fb_select_ring_domains(domains, rule["ring"], co, has_core, pack_id=p_id):
                if d.get("id"):
                    out.append(("domain", str(d["id"])))
        return out

    adj: dict[str, list[str]] = {}
    for did, dom in domains.items():
        adj[f"domain:{did}"] = [f"{k}:{v}" for k, v in collect_deps(dom.get("unlock_rules"))]
    for sid, sk in skills.items():
        targets = [f"domain:{sk['domain_id']}"] if sk.get("domain_id") else []
        targets.extend(f"{k}:{v}" for k, v in collect_deps(sk.get("unlock_rules")))
        adj[f"skill:{sid}"] = targets

    color: dict[str, int] = {}
    stack: list[str] = []
    seen_sigs: set[tuple[str, ...]] = set()

    def dfs(u: str) -> None:
        color[u] = 1
        stack.append(u)
        for v in adj.get(u, ()):
            st = color.get(v, 0)
            if st == 1:
                idx = stack.index(v)
                cyc = stack[idx:] + [v]
                sig = tuple(sorted(cyc[:-1]))
                if sig not in seen_sigs:
                    seen_sigs.add(sig)
                    errors.append(f"dependency cycle detected: {' -> '.join(cyc)}")
            elif st == 0 and v in adj:
                dfs(v)
        stack.pop()
        color[u] = 2

    for node in sorted(adj):
        if color.get(node, 0) == 0:
            dfs(node)

    return errors


def _fb_evaluate_learner_graph(catalog: dict[str, Any], achieved: Optional[dict[str, float]] = None) -> dict[str, Any]:
    raw_ach = achieved or {}
    domains = {k: v for k, v in (catalog.get("domains") or {}).items() if not v.get("disabled")}
    skills = {
        k: v
        for k, v in (catalog.get("skills") or {}).items()
        if not v.get("disabled") and v.get("domain_id") in domains
    }
    has_core = any(d.get("pack_id") == "core" for d in domains.values())
    unlocked_domains: set[str] = set()
    unlocked_skills: set[str] = set()
    eff: dict[str, float] = {sid: 0.0 for sid in skills}

    def eval_rule(rule: Any, depth: int = 0) -> bool:
        if depth > _MAX_RULE_DEPTH:
            return False
        if rule is None or not isinstance(rule, dict) or len(rule) == 0:
            return True
        if "all_of" in rule:
            return all(eval_rule(c, depth + 1) for c in (rule["all_of"] or []))
        if "any_of" in rule:
            chs = rule["any_of"] or []
            return True if not chs else any(eval_rule(c, depth + 1) for c in chs)
        rt = rule.get("type")
        is_soft = bool(rule.get("soft", False))
        if rt == "skill_min":
            sid = str(rule.get("skill_id") or "")
            if sid not in skills:
                return is_soft
            return eff.get(sid, 0.0) >= float(rule.get("min_level") or 0.0)
        if rt == "domain_count":
            did = str(rule.get("domain_id") or "")
            if did not in domains:
                return is_soft
            ml = float(rule.get("min_level") or 0.0)
            req = int(rule.get("count") or 1)
            return sum(1 for s, sk in skills.items() if sk.get("domain_id") == did and eff.get(s, 0.0) >= ml) >= req
        if rt == "domain_unlocked":
            did = str(rule.get("domain_id") or "")
            if did not in domains:
                return is_soft
            return did in unlocked_domains
        if rt == "ring_breadth":
            rv = rule.get("ring")
            if not _fb_is_valid_ring(rv):
                return False
            ml = float(rule.get("min_level") or 0.0)
            cpd = int(rule.get("count_per_domain") or 1)
            co = True if rule.get("core_only", True) is None else bool(rule.get("core_only", True))
            p_id = rule.get("pack_id") if isinstance(rule.get("pack_id"), str) else None
            tdoms = _fb_select_ring_domains(domains, rv, co, has_core, pack_id=p_id)
            if not tdoms:
                return True
            return all(
                sum(1 for s, sk in skills.items() if sk.get("domain_id") == d["id"] and eff.get(s, 0.0) >= ml) >= cpd
                for d in tdoms
            )
        return False

    for _ in range(len(domains) + len(skills) + 2):
        changed = False
        for did, dom in domains.items():
            if did not in unlocked_domains and eval_rule(dom.get("unlock_rules")):
                unlocked_domains.add(did)
                changed = True
        for sid, sk in skills.items():
            if sid not in unlocked_skills and sk.get("domain_id") in unlocked_domains and eval_rule(sk.get("unlock_rules")):
                unlocked_skills.add(sid)
                eff[sid] = float(raw_ach.get(sid, 0.0) or 0.0)
                changed = True
        if not changed:
            break

    return {
        "unlocked_domains": sorted(unlocked_domains),
        "unlocked_skills": sorted(unlocked_skills),
        "ring_breadth_by_tree": {},
    }


# =============================================================================
# Engine Loader (Live lc_engine with Graceful Fallback)
# =============================================================================

class EngineHandle:
    def __init__(self, lc_dir: Path, require_lc: bool = False) -> None:
        self.lc_dir = lc_dir
        self.is_live_lc = False
        self.lc_packs_dir: Optional[Path] = None
        self.note = ""

        self.load_catalog = _fb_load_catalog
        self.clear_catalog_cache = lambda: None
        self.validate_catalog = _fb_validate_catalog
        self.evaluate_learner_graph = _fb_evaluate_learner_graph
        self.is_empty_unlock_rule = _fb_is_empty_unlock_rule
        self.get_quiz_schema_version = _fb_get_quiz_schema_version
        self.get_quiz_covered_skill_ids = _fb_get_quiz_covered_skill_ids
        self.parse_svg_icon_file = _fb_parse_svg_icon_file
        self.is_valid_icon_name = _fb_is_valid_icon_name
        self.normalize_icon_name = _fb_normalize_icon_name

        try:
            lc_engine_dir = lc_dir / "lc_engine"
            if lc_engine_dir.is_dir() and (lc_engine_dir / "graph.py").is_file():
                if str(lc_dir) not in sys.path:
                    sys.path.insert(0, str(lc_dir))
                from lc_engine import graph as lc_graph
                from lc_engine import icons as lc_icons
                from lc_engine import packs as lc_packs

                self.load_catalog = lc_packs.load_catalog
                self.clear_catalog_cache = getattr(lc_packs, "clear_catalog_cache", lambda: None)
                self.validate_catalog = lc_graph.validate_catalog
                self.evaluate_learner_graph = lc_graph.evaluate_learner_graph
                self.is_empty_unlock_rule = lc_graph.is_empty_unlock_rule
                self.get_quiz_schema_version = lc_graph.get_quiz_schema_version
                self.get_quiz_covered_skill_ids = lc_graph.get_quiz_covered_skill_ids
                self.parse_svg_icon_file = lc_icons.parse_svg_icon_file
                self.is_valid_icon_name = lc_icons.is_valid_icon_name
                self.normalize_icon_name = lc_icons.normalize_icon_name
                self.is_live_lc = True
                p_dir = lc_dir / "packs"
                if p_dir.is_dir():
                    # Verify readability of packs directory
                    list(p_dir.iterdir())
                    self.lc_packs_dir = p_dir
                self.note = f"live lc_engine ({lc_dir})"
            else:
                self.note = f"standalone parity mode ({lc_dir} not found)"
        except (OSError, PermissionError, ImportError) as exc:
            self.note = f"standalone parity mode ({lc_dir} unavailable: {exc})"

        if require_lc and not self.is_live_lc:
            raise RuntimeError(
                f"--require-lc-engine specified, but LifeCurriculum engine could not be loaded: {self.note}"
            )


# =============================================================================
# Helpers
# =============================================================================

def _rel(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(REPO_ROOT.resolve()))
    except ValueError:
        return str(path)


def _find_line(path: Path, needle: str) -> Optional[int]:
    if not needle:
        return None
    try:
        for idx, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if needle in line:
                return idx
    except OSError:
        return None
    return None


def _loc(path: Path, needle: str = "") -> str:
    rel = _rel(path)
    ln = _find_line(path, needle) if needle else None
    return f"{rel}:{ln}" if ln else rel


def _is_valid_isbn13(isbn_raw: str) -> tuple[bool, str]:
    if not re.fullmatch(r"[\d\s-]+", isbn_raw or ""):
        return False, f"unexpected characters in ISBN-13 ({isbn_raw!r})"
    digits = [int(c) for c in isbn_raw if c.isdigit()]
    if len(digits) != 13:
        return False, f"expected 13 digits, got {len(digits)} ({isbn_raw!r})"
    total = sum(d * (1 if i % 2 == 0 else 3) for i, d in enumerate(digits[:12]))
    expected = (10 - (total % 10)) % 10
    if expected != digits[12]:
        return False, f"check digit mismatch (got {digits[12]}, expected {expected}) in {isbn_raw!r}"
    return True, ""


def _scan_banned_phrases(obj: Any, filepath: Path, errors: list[str], ctx: str = "") -> None:
    if isinstance(obj, str):
        for pat, reason in BANNED_CRITERIA_PATTERNS:
            if pat.search(obj):
                errors.append(f"{_loc(filepath, obj[:40])}: {ctx} banned phrase ({reason}) -> {obj!r}")
    elif isinstance(obj, list):
        for i, item in enumerate(obj):
            _scan_banned_phrases(item, filepath, errors, f"{ctx}[{i}]")
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("id", "domain_id", "skill_id", "url", "isbn", "source_repo", "source_path", "icon", "accent_hint"):
                continue
            _scan_banned_phrases(v, filepath, errors, f"{ctx}.{k}" if ctx else str(k))


def _walk_rules(rule: Any, visitor: Any, path_prefix: str = "unlock_rules") -> None:
    if isinstance(rule, dict):
        visitor(rule, path_prefix)
        if isinstance(rule.get("all_of"), list):
            for i, ch in enumerate(rule["all_of"]):
                _walk_rules(ch, visitor, f"{path_prefix}.all_of[{i}]")
        if isinstance(rule.get("any_of"), list):
            for i, ch in enumerate(rule["any_of"]):
                _walk_rules(ch, visitor, f"{path_prefix}.any_of[{i}]")


def _stage_symlinks(target_dirs: list[Path], tmp_root: Path) -> Path:
    for d in target_dirs:
        link = tmp_root / d.name
        if not link.exists():
            os.symlink(d.resolve(), link)
    return tmp_root


# =============================================================================
# Core Validation Routines
# =============================================================================

def discover_target_pack_dirs(packs_dir: Path, ring: Optional[int]) -> tuple[list[Path], list[str]]:
    errors: list[str] = []
    if not packs_dir.is_dir():
        return [], [f"Packs directory does not exist: {_rel(packs_dir)}"]

    if ring is not None:
        expected_dir = packs_dir / f"ep-ring-{ring}"
        if not expected_dir.is_dir():
            return [], [f"Ring {ring} pack directory not found: {_rel(expected_dir)}"]
        if not (expected_dir / "pack.json").is_file():
            return [], [f"Missing pack manifest: {_rel(expected_dir / 'pack.json')}"]
        return [expected_dir], []

    found = sorted(
        p
        for p in packs_dir.iterdir()
        if p.is_dir() and not p.name.startswith(".") and (p / "pack.json").is_file()
    )
    if not found:
        return [], [f"No curriculum packs found in {_rel(packs_dir)}."]
    return found, errors


def check_disk_files_and_quality(
    pack_dirs: list[Path],
    engine: EngineHandle,
) -> tuple[list[str], dict[str, Any]]:
    """Run raw-disk JSON, metadata, SVG, and all editorial quality gate checks with file:line locators."""
    errors: list[str] = []
    stats = {
        "packs": 0,
        "domains": 0,
        "skills": 0,
        "quizzes": 0,
        "quiz_items": 0,
        "resources": 0,
        "books": 0,
        "svgs": 0,
        "habits": [],
        "ring1_roots": [],
    }

    for pdir in pack_dirs:
        stats["packs"] += 1
        pack_file = pdir / "pack.json"
        try:
            pack_raw = json.loads(pack_file.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"{_rel(pack_file)}:{exc.lineno}: invalid JSON ({exc.msg})")
            continue
        except OSError as exc:
            errors.append(f"{_rel(pack_file)}: unreadable ({exc})")
            continue

        if not isinstance(pack_raw, dict):
            errors.append(f"{_rel(pack_file)}: pack.json must be a JSON object")
            continue

        pid = str(pack_raw.get("id") or "")
        if pid != pdir.name:
            loc = _loc(pack_file, '"id"')
            errors.append(f"{loc}: pack id {pid!r} must match directory name {pdir.name!r}")

        m_ring = re.fullmatch(r"ep-ring-([1-3])", pdir.name)
        expected_ring = int(m_ring.group(1)) if m_ring else None

        if pack_raw.get("tree_id") != EXPECTED_TREE_ID:
            errors.append(f"{_loc(pack_file, 'tree_id')}: tree_id must be {EXPECTED_TREE_ID!r} (got {pack_raw.get('tree_id')!r})")
        if pack_raw.get("tree_name") != EXPECTED_TREE_NAME:
            errors.append(f"{_loc(pack_file, 'tree_name')}: tree_name must be {EXPECTED_TREE_NAME!r} (got {pack_raw.get('tree_name')!r})")
        if pack_raw.get("ring_horizon_label") != EXPECTED_HORIZON_LABEL:
            errors.append(
                f"{_loc(pack_file, 'ring_horizon_label')}: ring_horizon_label must be {EXPECTED_HORIZON_LABEL!r} "
                f"(got {pack_raw.get('ring_horizon_label')!r})"
            )
        rtitles = pack_raw.get("ring_titles")
        if not isinstance(rtitles, dict):
            errors.append(f"{_loc(pack_file, 'ring_titles')}: missing or invalid 'ring_titles' object")
        else:
            for rk, rv in EXPECTED_RING_TITLES.items():
                if rtitles.get(rk) != rv:
                    rk_loc = _loc(pack_file, f'"{rk}"')
                    errors.append(
                        f"{rk_loc}: ring_titles[{rk!r}] should be {rv!r} (got {rtitles.get(rk)!r})"
                    )
        if not isinstance(pack_raw.get("tree_description"), str) or not pack_raw["tree_description"].strip():
            errors.append(f"{_loc(pack_file, 'tree_description')}: {pdir.name} pack.json must include non-empty 'tree_description'")
        if not re.fullmatch(r"\d+\.\d+\.\d+", str(pack_raw.get("version") or "")):
            errors.append(f"{_loc(pack_file, 'version')}: version must be semver X.Y.Z (got {pack_raw.get('version')!r})")
        if pack_raw.get("requires"):
            errors.append(
                f"{_loc(pack_file, 'requires')}: use soft 'recommends' instead of hard 'requires' so each ring pack installs standalone"
            )
        if pack_raw.get("source_repo") != EXPECTED_SOURCE_REPO:
            errors.append(
                f"{_loc(pack_file, 'source_repo')}: source_repo must be {EXPECTED_SOURCE_REPO!r} (got {pack_raw.get('source_repo')!r})"
            )
        if pack_raw.get("source_branch") != "main":
            errors.append(
                f"{_loc(pack_file, 'source_branch')}: source_branch must be 'main' (got {pack_raw.get('source_branch')!r})"
            )
        if pack_raw.get("source_path") != f"packs/{pdir.name}":
            errors.append(
                f"{_loc(pack_file, 'source_path')}: source_path must be 'packs/{pdir.name}' (got {pack_raw.get('source_path')!r})"
            )
        recs = pack_raw.get("recommends")
        if recs is not None:
            if not isinstance(recs, list):
                errors.append(f"{_loc(pack_file, 'recommends')}: recommends must be a list")
            else:
                for ridx, rec in enumerate(recs):
                    if not isinstance(rec, dict):
                        errors.append(f"{_loc(pack_file, 'recommends')}: recommends[{ridx}] must be an object")
                        continue
                    rid = str(rec.get("id") or "")
                    if not re.fullmatch(r"ep-ring-[1-3]", rid):
                        errors.append(f"{_loc(pack_file, rid or 'recommends')}: recommends[{ridx}].id invalid ({rid!r})")
                    if rec.get("source_repo") != EXPECTED_SOURCE_REPO or rec.get("source_branch") != "main" or rec.get("source_path") != f"packs/{rid}":
                        errors.append(f"{_loc(pack_file, rid or 'recommends')}: recommends[{ridx}] source metadata mismatch")
        _scan_banned_phrases(pack_raw, pack_file, errors, "pack")

        # SVG icon checks
        icons_dir = pdir / "icons"
        valid_svg_stems: set[str] = set()
        if not icons_dir.is_dir():
            errors.append(f"{_rel(pdir)}: missing icons/ directory for custom monochrome SVG domain emblems")
        else:
            svg_files = sorted(icons_dir.glob("*.svg"))
            if not svg_files:
                errors.append(f"{_rel(icons_dir)}: no *.svg files found")
            for svg_path in svg_files:
                if svg_path.name.startswith("."):
                    continue
                stats["svgs"] += 1
                ikey = engine.normalize_icon_name(svg_path.stem)
                if not engine.is_valid_icon_name(ikey):
                    errors.append(
                        f"{_rel(svg_path)}: invalid icon filename (must be lowercase letters, digits, '.', '_', or '-')"
                    )
                    continue
                try:
                    engine.parse_svg_icon_file(svg_path)
                    svg_root = ET.fromstring(svg_path.read_text(encoding="utf-8"))
                    if svg_root.attrib.get("viewBox") != "0 0 24 24":
                        errors.append(f"{_rel(svg_path)}: root <svg> must have viewBox='0 0 24 24'")
                    if svg_root.attrib.get("fill") != "none" or svg_root.attrib.get("stroke") != "currentColor" or svg_root.attrib.get("stroke-width") != "2":
                        errors.append(f"{_rel(svg_path)}: root <svg> must use fill='none' stroke='currentColor' stroke-width='2'")
                    valid_svg_stems.add(ikey)
                except (OSError, ValueError, ET.ParseError) as exc:
                    errors.append(f"{_rel(svg_path)}: SVG validation failed: {exc}")

        domains_root = pdir / "domains"
        if not domains_root.is_dir():
            errors.append(f"{_rel(pdir)}: missing domains/ directory")
            continue

        domain_dirs = sorted(d for d in domains_root.iterdir() if d.is_dir() and not d.name.startswith("."))
        if not domain_dirs:
            errors.append(f"{_rel(domains_root)}: no domain directories found")
            continue

        for ddir in domain_dirs:
            stats["domains"] += 1
            dfile = ddir / "domain.json"
            if not dfile.is_file():
                errors.append(f"{_rel(ddir)}: missing domain.json")
                continue
            try:
                dom = json.loads(dfile.read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                errors.append(f"{_rel(dfile)}:{exc.lineno}: invalid JSON ({exc.msg})")
                continue

            did = str(dom.get("id") or "")
            if did != ddir.name:
                errors.append(f"{_loc(dfile, 'id')}: domain id {did!r} must match folder name {ddir.name!r}")
            if expected_ring is not None and dom.get("ring") != expected_ring:
                errors.append(f"{_loc(dfile, 'ring')}: expected ring {expected_ring} in {pdir.name}, got {dom.get('ring')!r}")
            icon_slug = str(dom.get("icon") or "").strip().lower()
            if not icon_slug:
                errors.append(f"{_loc(dfile, 'icon')}: missing 'icon' slug")
            elif icon_slug != did:
                errors.append(f"{_loc(dfile, 'icon')}: domain icon {icon_slug!r} must match domain id {did!r}")
            elif icons_dir.is_dir() and icon_slug not in valid_svg_stems:
                svg_rel = _rel(icons_dir / f"{icon_slug}.svg")
                errors.append(
                    f"{_loc(dfile, 'icon')}: domain icon {icon_slug!r} has no valid SVG at {svg_rel}"
                )
            accent = str(dom.get("accent_hint") or "")
            if not re.fullmatch(r"#[0-9a-fA-F]{6}", accent):
                errors.append(f"{_loc(dfile, 'accent_hint')}: accent_hint must be a 6-digit hex color (got {accent!r})")
            _scan_banned_phrases(dom, dfile, errors, "domain")

            # Domain unlock_rules checks (only 2.0/3.0 min_level, explicit pack_id + soft on cross-pack ring_breadth)
            def check_dom_rule(node: dict[str, Any], rpath: str) -> None:
                if "min_level" in node and _fb_is_number(node["min_level"]):
                    ml = float(node["min_level"])
                    if ml not in (2.0, 3.0):
                        errors.append(f"{_loc(dfile, 'min_level')}: min_level={ml} in {rpath} must be 2.0 or 3.0")
                if node.get("type") == "ring_breadth":
                    p_id = node.get("pack_id")
                    if not isinstance(p_id, str) or not p_id.strip().startswith("ep-ring-"):
                        errors.append(
                            f"{_loc(dfile, 'ring_breadth')}: {rpath} MUST specify explicit pack_id (e.g. 'ep-ring-1') to prevent cross-tree bleed (got {p_id!r})"
                        )
                    if p_id != pid and node.get("soft") is not True:
                        errors.append(
                            f"{_loc(dfile, 'ring_breadth')}: cross-pack {rpath} MUST set \"soft\": true"
                        )

            _walk_rules(dom.get("unlock_rules"), check_dom_rule)

            # Skills
            sdir = ddir / "skills"
            if not sdir.is_dir():
                errors.append(f"{_rel(ddir)}: missing skills/ directory")
                continue

            skill_files = sorted(f for f in sdir.glob("*.json") if not f.name.startswith("."))
            if not skill_files:
                errors.append(f"{_rel(sdir)}: no skill JSON files found")

            for sfile in skill_files:
                stats["skills"] += 1
                try:
                    sk = json.loads(sfile.read_text(encoding="utf-8"))
                except json.JSONDecodeError as exc:
                    errors.append(f"{_rel(sfile)}:{exc.lineno}: invalid JSON ({exc.msg})")
                    continue

                expected_sid = f"{ddir.name}.{sfile.stem}"
                sid = str(sk.get("id") or "")
                if sid != expected_sid:
                    errors.append(f"{_loc(sfile, 'id')}: skill id {sid!r} must match '{expected_sid}'")
                if sk.get("domain_id") != ddir.name:
                    errors.append(f"{_loc(sfile, 'domain_id')}: domain_id {sk.get('domain_id')!r} must match '{ddir.name}'")

                # Explicit skill_type on disk (never omitted!)
                if "skill_type" not in sk or sk.get("skill_type") not in ("capability", "habit"):
                    errors.append(
                        f"{_loc(sfile, 'skill_type')}: explicit 'skill_type' ('capability' or 'habit') is required on disk (got {sk.get('skill_type')!r})"
                    )
                elif sk["skill_type"] == "habit":
                    stats["habits"].append(sid or expected_sid)

                is_root = dom.get("ring") == 1 and engine.is_empty_unlock_rule(sk.get("unlock_rules"))
                if is_root:
                    stats["ring1_roots"].append(sid or expected_sid)
                    if sk.get("skill_type") == "habit":
                        errors.append(
                            f"{_loc(sfile, 'skill_type')}: Ring 1 Day-1 root skill cannot have skill_type='habit'"
                        )

                # Skill unlock_rules checks
                def check_skill_rule(node: dict[str, Any], rpath: str, _sfile: Path = sfile, _pid: str = pid) -> None:
                    if "min_level" in node and _fb_is_number(node["min_level"]):
                        ml = float(node["min_level"])
                        if ml not in (2.0, 3.0):
                            errors.append(
                                f"{_loc(_sfile, 'min_level')}: min_level={ml} in {rpath} must be 2.0 or 3.0"
                            )
                    if node.get("type") == "ring_breadth":
                        p_id = node.get("pack_id")
                        if not isinstance(p_id, str) or not p_id.strip().startswith("ep-ring-"):
                            errors.append(
                                f"{_loc(_sfile, 'ring_breadth')}: {rpath} MUST specify explicit pack_id starting with 'ep-ring-' (got {p_id!r})"
                            )
                        if p_id != _pid and node.get("soft") is not True:
                            errors.append(
                                f"{_loc(_sfile, 'ring_breadth')}: cross-pack {rpath} MUST set \"soft\": true"
                            )

                _walk_rules(sk.get("unlock_rules"), check_skill_rule)

                # Resources checks
                res_list = sk.get("resources")
                if not isinstance(res_list, list) or len(res_list) < 1:
                    errors.append(f"{_loc(sfile, 'resources')}: must include at least 1 verified resource")
                else:
                    for ridx, res in enumerate(res_list):
                        stats["resources"] += 1
                        if not isinstance(res, dict):
                            errors.append(f"{_rel(sfile)}: resources[{ridx}] must be an object")
                            continue
                        rtitle = str(res.get("title") or "")
                        ab = res.get("age_band")
                        if ab not in EP_ALLOWED_AGE_BANDS:
                            errors.append(
                                f"{_loc(sfile, rtitle or 'age_band')}: resources[{ridx}].age_band must be 'all-ages' or '12-18' (got {ab!r})"
                            )
                        rtype = res.get("type")
                        if rtype == "book":
                            stats["books"] += 1
                            isbn = str(res.get("isbn") or "").strip()
                            ok_isbn, reason_isbn = _is_valid_isbn13(isbn)
                            if not ok_isbn:
                                errors.append(
                                    f"{_loc(sfile, isbn or rtitle)}: book {rtitle!r} invalid ISBN-13: {reason_isbn}"
                                )
                        url = res.get("url")
                        if rtype != "book" and (not isinstance(url, str) or not url.strip()):
                            errors.append(
                                f"{_loc(sfile, rtitle)}: non-book resource {rtitle!r} missing required https:// url"
                            )
                        if isinstance(url, str) and url.strip():
                            cu = url.strip()
                            pu = urllib.parse.urlparse(cu)
                            if pu.scheme != "https" or not pu.netloc or any(ch.isspace() for ch in cu):
                                errors.append(
                                    f"{_loc(sfile, cu)}: resource {rtitle!r} url must be a valid https:// URL (got {url!r})"
                                )

                # Scale label & banned phrase checks
                scale = sk.get("scale")
                if not isinstance(scale, dict):
                    errors.append(f"{_loc(sfile, 'scale')}: missing or invalid 'scale' object")
                else:
                    t2 = scale.get("2.0") if isinstance(scale.get("2.0"), dict) else {}
                    t2_label = str(t2.get("label") or "")
                    if t2_label != "Foundational Knowledge":
                        t2_loc = _loc(sfile, t2_label or '"2.0"')
                        errors.append(
                            f"{t2_loc}: scale['2.0'].label must be 'Foundational Knowledge' (got {t2_label!r})"
                        )
                    t4 = scale.get("4.0") if isinstance(scale.get("4.0"), dict) else {}
                    t4_label = str(t4.get("label") or "")
                    if "complete at least one" not in t4_label.lower():
                        t4_loc = _loc(sfile, t4_label or '"4.0"')
                        errors.append(
                            f"{t4_loc}: scale['4.0'].label must include '(Complete at least one)' (got {t4_label!r})"
                        )

                _scan_banned_phrases(sk, sfile, errors, "skill")

            # Quiz v2 & psychometric checks
            qfile = ddir / "quiz.json"
            if not qfile.is_file():
                errors.append(f"{_rel(ddir)}: missing quiz.json (100% v2 quiz coverage required)")
                continue
            stats["quizzes"] += 1
            try:
                quiz = json.loads(qfile.read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                errors.append(f"{_rel(qfile)}:{exc.lineno}: invalid JSON ({exc.msg})")
                continue

            if engine.get_quiz_schema_version(quiz) != 2:
                errors.append(f"{_loc(qfile, 'schema_version')}: quiz must use schema_version: 2")
                continue

            _scan_banned_phrases(quiz, qfile, errors, "quiz")

            pos_counts: dict[str, int] = {}
            dom_q_total = 0
            dom_longest_corr = 0
            skill_key_seqs: list[tuple[str, ...]] = []
            for sc in quiz.get("skill_checks") or []:
                if not isinstance(sc, dict):
                    continue
                sc_sid = str(sc.get("skill_id") or "")
                seq: list[str] = []
                for item in sc.get("questions") or []:
                    if not isinstance(item, dict):
                        continue
                    stats["quiz_items"] += 1
                    dom_q_total += 1
                    qid = str(item.get("id") or "")
                    non_unsure = [o for o in (item.get("options") or []) if isinstance(o, dict) and not o.get("is_unsure")]
                    correct_opts = [o for o in non_unsure if o.get("correct")]
                    wrong_opts = [o for o in non_unsure if not o.get("correct")]
                    if correct_opts:
                        cid = str(correct_opts[0].get("id") or "")
                        pos_counts[cid] = pos_counts.get(cid, 0) + 1
                        seq.append(cid)
                    if correct_opts and wrong_opts:
                        corr_len = len(str(correct_opts[0].get("label") or ""))
                        max_wrong = max(len(str(o.get("label") or "")) for o in wrong_opts)
                        if corr_len > max_wrong:
                            dom_longest_corr += 1
                        if corr_len > max_wrong * 1.65 and (corr_len - max_wrong) >= 25:
                            errors.append(
                                f"{_loc(qfile, qid)}: severe option-length bias on {sc_sid}/{qid} "
                                f"(correct={corr_len} chars vs max_wrong={max_wrong} chars; ratio={corr_len / max(max_wrong, 1):.2f}x, diff=+{corr_len - max_wrong})"
                            )
                if seq:
                    skill_key_seqs.append(tuple(seq))

            if dom_q_total >= 6 and pos_counts:
                top_id, top_cnt = max(pos_counts.items(), key=lambda kv: kv[1])
                if top_cnt / dom_q_total > 0.60:
                    errors.append(
                        f"{_rel(qfile)}: answer-position skew in {did!r} "
                        f"({top_cnt}/{dom_q_total} = {top_cnt / dom_q_total:.0%} correct answers at option {top_id!r}; balance across a/b/c)"
                    )
                if dom_longest_corr / dom_q_total > 0.55:
                    errors.append(
                        f"{_rel(qfile)}: domain-wide longest-option bias in {did!r} "
                        f"({dom_longest_corr}/{dom_q_total} = {dom_longest_corr / dom_q_total:.0%} items have longest option correct; target <=55%)"
                    )
            if len(skill_key_seqs) >= 4:
                seq_freq: dict[tuple[str, ...], int] = {}
                for sq in skill_key_seqs:
                    seq_freq[sq] = seq_freq.get(sq, 0) + 1
                top_seq, top_seq_cnt = max(seq_freq.items(), key=lambda kv: kv[1])
                if top_seq_cnt / len(skill_key_seqs) > 0.75:
                    errors.append(
                        f"{_rel(qfile)}: static per-skill key sequence {top_seq} repeated on {top_seq_cnt}/{len(skill_key_seqs)} skills in {did!r}"
                    )

            if did in SAFETY_CRITICAL_DOMAINS:
                has_cs = any(
                    bool(item.get("critical_safety"))
                    for sc in (quiz.get("skill_checks") or [])
                    if isinstance(sc, dict)
                    for item in (sc.get("questions") or [])
                    if isinstance(item, dict)
                )
                if not has_cs:
                    errors.append(
                        f"{_rel(qfile)}: safety-critical domain {did!r} must mark at least one life-safety item with critical_safety=true"
                    )

    return errors, stats


def check_standalone_packs(pack_dirs: list[Path], engine: EngineHandle) -> list[str]:
    """Validate each ring pack completely standalone (proves all cross-pack unlock rules set soft: true)."""
    errors: list[str] = []
    for pdir in pack_dirs:
        with tempfile.TemporaryDirectory(prefix=f"ep_standalone_{pdir.name}_") as td:
            staged = _stage_symlinks([pdir], Path(td))
            engine.clear_catalog_cache()
            try:
                cat = engine.load_catalog(None, packs_dir=staged, include_disabled=True)
            except Exception as exc:
                errors.append(f"[standalone:{pdir.name}] load_catalog failed: {exc}")
                continue
            for w in cat.get("warnings") or []:
                errors.append(f"[standalone:{pdir.name}] warning: {w.get('message', w)}")
            for err in engine.validate_catalog(cat, strict_v2=True):
                errors.append(f"[standalone:{pdir.name}] {err}")
            try:
                engine.evaluate_learner_graph(cat, {})
                all_at_3 = {sid: 3.0 for sid in (cat.get("skills") or {})}
                full_eval = engine.evaluate_learner_graph(cat, all_at_3)
                locked_doms = sorted(set((cat.get("domains") or {}).keys()) - set(full_eval.get("unlocked_domains", [])))
                locked_sks = sorted(set((cat.get("skills") or {}).keys()) - set(full_eval.get("unlocked_skills", [])))
                if locked_doms:
                    errors.append(f"[standalone:{pdir.name}] unreachable domain(s) standalone at all-3.0: {locked_doms}")
                if locked_sks:
                    errors.append(f"[standalone:{pdir.name}] unreachable skill(s) standalone at all-3.0: {locked_sks}")
            except Exception as exc:
                errors.append(f"[standalone:{pdir.name}] evaluate_learner_graph failed: {exc}")
    return errors


def check_combined_ep(pack_dirs: list[Path], engine: EngineHandle) -> tuple[list[str], dict[str, Any]]:
    """Validate all target EmergencyPrep packs loaded together (DAG, tree cohesion, soft-ref typos)."""
    errors: list[str] = []
    summary: dict[str, Any] = {}
    with tempfile.TemporaryDirectory(prefix="ep_combined_") as td:
        staged = _stage_symlinks(pack_dirs, Path(td))
        engine.clear_catalog_cache()
        try:
            cat = engine.load_catalog(None, packs_dir=staged, include_disabled=True)
        except Exception as exc:
            return [f"[combined] load_catalog failed: {exc}"], summary

        for w in cat.get("warnings") or []:
            errors.append(f"[combined] warning: {w.get('message', w)}")
        for err in engine.validate_catalog(cat, strict_v2=True):
            errors.append(f"[combined] {err}")

        trees = cat.get("trees") or []
        ep_trees = [t for t in trees if t.get("id") == EXPECTED_TREE_ID]
        if len(trees) != 1 or len(ep_trees) != 1:
            errors.append(
                f"[combined] expected exactly 1 unified tree '{EXPECTED_TREE_ID}', got {[t.get('id') for t in trees]}"
            )

        domains = cat.get("domains") or {}
        skills = cat.get("skills") or {}
        loaded_pack_ids = set((cat.get("packs") or {}).keys())
        all_three_present = {"ep-ring-1", "ep-ring-2", "ep-ring-3"}.issubset(loaded_pack_ids)

        # Soft-ref typo check: if target domain is loaded (or all 3 rings are loaded), soft refs MUST resolve!
        def check_soft_targets(rule: Any, owner: str) -> None:
            def visit(node: dict[str, Any], rpath: str) -> None:
                rt = node.get("type")
                if rt == "skill_min":
                    sid = str(node.get("skill_id") or "")
                    target_dom = sid.split(".", 1)[0] if "." in sid else ""
                    if sid and sid not in skills and (all_three_present or target_dom in domains):
                        errors.append(f"[combined] {owner} {rpath}: unresolved soft skill_id '{sid}' (possible typo)")
                elif rt in ("domain_count", "domain_unlocked"):
                    did = str(node.get("domain_id") or "")
                    if did and did not in domains and all_three_present:
                        errors.append(f"[combined] {owner} {rpath}: unresolved soft domain_id '{did}' (possible typo)")
                elif rt == "ring_breadth":
                    p_id = str(node.get("pack_id") or "")
                    if all_three_present and p_id not in loaded_pack_ids:
                        errors.append(f"[combined] {owner} {rpath}: ring_breadth pack_id '{p_id}' not found in loaded packs")

            _walk_rules(rule, visit)

        for did, dom in sorted(domains.items()):
            check_soft_targets(dom.get("unlock_rules"), f"domain:{did}")
        for sid, sk in sorted(skills.items()):
            check_soft_targets(sk.get("unlock_rules"), f"skill:{sid}")

        # Day-1 evaluation + full-tree unlock reachability test when all 3 rings are present
        day1 = engine.evaluate_learner_graph(cat, {})
        summary["day1_unlocked_domains"] = day1.get("unlocked_domains", [])
        summary["day1_unlocked_skills"] = day1.get("unlocked_skills", [])
        summary["all_three_present"] = all_three_present

        if all_three_present:
            # Verify that achieving all skills at 3.0 unlocks 100% of all 7 domains and all skills (no unreachable nodes!)
            all_at_3 = {sid: 3.0 for sid in skills}
            full_eval = engine.evaluate_learner_graph(cat, all_at_3)
            locked_doms = sorted(set(domains.keys()) - set(full_eval.get("unlocked_domains", [])))
            locked_sks = sorted(set(skills.keys()) - set(full_eval.get("unlocked_skills", [])))
            if locked_doms:
                errors.append(f"[combined] unreachable domain(s) even at all-3.0 mastery: {locked_doms}")
            if locked_sks:
                errors.append(f"[combined] unreachable skill(s) even at all-3.0 mastery: {locked_sks}")

    return errors, summary


def check_coinstall_with_life_curriculum(
    ep_pack_dirs: list[Path],
    engine: EngineHandle,
) -> tuple[list[str], str]:
    """Verify zero collisions and zero cross-tree bleed when co-installed with lifeCurriculum/packs."""
    errors: list[str] = []

    if engine.lc_packs_dir is None:
        # Fallback collision check against known LifeCurriculum IDs
        with tempfile.TemporaryDirectory(prefix="ep_fb_col_") as td:
            staged = _stage_symlinks(ep_pack_dirs, Path(td))
            cat = engine.load_catalog(None, packs_dir=staged, include_disabled=True)
            pack_overlap = sorted(set((cat.get("packs") or {}).keys()) & KNOWN_LIFE_CURRICULUM_PACK_IDS)
            dom_overlap = sorted(set((cat.get("domains") or {}).keys()) & KNOWN_LIFE_CURRICULUM_DOMAIN_IDS)
            if pack_overlap:
                errors.append(f"[co-install:fallback] pack_id collision with lifeCurriculum: {pack_overlap}")
            if dom_overlap:
                errors.append(f"[co-install:fallback] domain_id collision with lifeCurriculum: {dom_overlap}")
        return errors, "fallback ID-set check (lifeCurriculum/packs unavailable in current environment)"

    lc_pack_dirs = sorted(
        p
        for p in engine.lc_packs_dir.iterdir()
        if p.is_dir() and not p.name.startswith(".") and (p / "pack.json").is_file()
    )

    # Load each side independently to detect any ID collisions before merge
    engine.clear_catalog_cache()
    lc_cat = engine.load_catalog(None, packs_dir=engine.lc_packs_dir, include_disabled=True)
    with tempfile.TemporaryDirectory(prefix="ep_only_") as td_ep:
        staged_ep = _stage_symlinks(ep_pack_dirs, Path(td_ep))
        engine.clear_catalog_cache()
        ep_cat = engine.load_catalog(None, packs_dir=staged_ep, include_disabled=True)

    pack_overlap = sorted(set(lc_cat["packs"].keys()) & set(ep_cat["packs"].keys()))
    dom_overlap = sorted(set(lc_cat["domains"].keys()) & set(ep_cat["domains"].keys()))
    skill_overlap = sorted(set(lc_cat["skills"].keys()) & set(ep_cat["skills"].keys()))
    if pack_overlap:
        errors.append(f"[co-install] pack_id collision with lifeCurriculum: {pack_overlap}")
    if dom_overlap:
        errors.append(f"[co-install] domain_id collision with lifeCurriculum: {dom_overlap}")
    if skill_overlap:
        errors.append(f"[co-install] skill_id collision with lifeCurriculum: {skill_overlap}")

    with tempfile.TemporaryDirectory(prefix="ep_coinstall_") as td_both:
        staged_both = _stage_symlinks(lc_pack_dirs + ep_pack_dirs, Path(td_both))
        engine.clear_catalog_cache()
        both_cat = engine.load_catalog(None, packs_dir=staged_both, include_disabled=True)

        for w in both_cat.get("warnings") or []:
            errors.append(f"[co-install] warning: {w.get('message', w)}")
        for err in engine.validate_catalog(both_cat, strict_v2=True):
            errors.append(f"[co-install] {err}")

        # Verify trees stay cleanly separated
        trees_by_id = {t["id"]: t for t in (both_cat.get("trees") or [])}
        if EXPECTED_TREE_ID not in trees_by_id:
            errors.append(f"[co-install] missing tree '{EXPECTED_TREE_ID}' in co-installed catalog")
        if "life-curriculum" not in trees_by_id:
            errors.append("[co-install] missing tree 'life-curriculum' in co-installed catalog")
        if EXPECTED_TREE_ID in trees_by_id and "life-curriculum" in trees_by_id:
            t_ep = trees_by_id[EXPECTED_TREE_ID]
            t_lc = trees_by_id["life-curriculum"]
            shared_packs = sorted(set(t_ep["pack_ids"]) & set(t_lc["pack_ids"]))
            shared_doms = sorted(set(t_ep["domain_ids"]) & set(t_lc["domain_ids"]))
            if shared_packs:
                errors.append(f"[co-install] cross-tree pack bleed: {shared_packs}")
            if shared_doms:
                errors.append(f"[co-install] cross-tree domain bleed: {shared_doms}")

        # Verify zero cross-tree unlock bleed:
        # Achieving 4.0 on ALL life-curriculum skills MUST NOT unlock any additional EmergencyPrep domains/skills!
        ep_dom_ids = set(ep_cat["domains"].keys())
        ep_skill_ids = set(ep_cat["skills"].keys())
        lc_skill_ids = set(lc_cat["skills"].keys())

        eval_zero = engine.evaluate_learner_graph(both_cat, {})
        eval_lc_max = engine.evaluate_learner_graph(both_cat, {sid: 4.0 for sid in lc_skill_ids})

        ep_doms_zero = sorted(set(eval_zero["unlocked_domains"]) & ep_dom_ids)
        ep_doms_lc_max = sorted(set(eval_lc_max["unlocked_domains"]) & ep_dom_ids)
        if ep_doms_zero != ep_doms_lc_max:
            errors.append(
                f"[co-install] cross-tree bleed: mastering life-curriculum unlocked EmergencyPrep domains "
                f"{sorted(set(ep_doms_lc_max) - set(ep_doms_zero))}"
            )

        ep_sks_zero = sorted(set(eval_zero["unlocked_skills"]) & ep_skill_ids)
        ep_sks_lc_max = sorted(set(eval_lc_max["unlocked_skills"]) & ep_skill_ids)
        if ep_sks_zero != ep_sks_lc_max:
            errors.append(
                f"[co-install] cross-tree bleed: mastering life-curriculum unlocked EmergencyPrep skills "
                f"{sorted(set(ep_sks_lc_max) - set(ep_sks_zero))}"
            )

        # Reverse check: mastering all EmergencyPrep skills MUST NOT unlock any additional LifeCurriculum domains/skills!
        eval_ep_max = engine.evaluate_learner_graph(both_cat, {sid: 4.0 for sid in ep_skill_ids})
        lc_dom_ids = set(lc_cat["domains"].keys())
        lc_doms_zero = sorted(set(eval_zero["unlocked_domains"]) & lc_dom_ids)
        lc_doms_ep_max = sorted(set(eval_ep_max["unlocked_domains"]) & lc_dom_ids)
        if lc_doms_zero != lc_doms_ep_max:
            errors.append(
                f"[co-install] cross-tree bleed: mastering EmergencyPrep unlocked life-curriculum domains "
                f"{sorted(set(lc_doms_ep_max) - set(lc_doms_zero))}"
            )
        lc_sks_zero = sorted(set(eval_zero["unlocked_skills"]) & lc_skill_ids)
        lc_sks_ep_max = sorted(set(eval_ep_max["unlocked_skills"]) & lc_skill_ids)
        if lc_sks_zero != lc_sks_ep_max:
            errors.append(
                f"[co-install] cross-tree bleed: mastering EmergencyPrep unlocked life-curriculum skills "
                f"{sorted(set(lc_sks_ep_max) - set(lc_sks_zero))}"
            )

        # Check ring_breadth_by_tree isolation
        rb_by_tree = eval_zero.get("ring_breadth_by_tree") or {}
        if "life-curriculum" in rb_by_tree:
            lc_r1_expected = sum(
                1 for d in lc_cat["domains"].values() if not d.get("disabled") and d.get("ring") == 1
            )
            lc_r1_actual = (rb_by_tree["life-curriculum"].get("1") or {}).get("core_domains_total")
            if lc_r1_actual != lc_r1_expected:
                errors.append(
                    f"[co-install] life-curriculum Ring 1 breadth count mutated ({lc_r1_actual} != {lc_r1_expected})"
                )
        if EXPECTED_TREE_ID in rb_by_tree and "ep-ring-1" in ep_cat["packs"]:
            ep_r1_expected = sum(
                1 for d in ep_cat["domains"].values() if not d.get("disabled") and d.get("ring") == 1
            )
            ep_r1_actual = (rb_by_tree[EXPECTED_TREE_ID].get("1") or {}).get("core_domains_total")
            if ep_r1_actual != ep_r1_expected:
                errors.append(
                    f"[co-install] emergency-prep Ring 1 breadth count mutated ({ep_r1_actual} != {ep_r1_expected})"
                )

    return errors, f"live co-install with {len(lc_pack_dirs)} lifeCurriculum pack(s) ({engine.lc_packs_dir})"


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate EmergencyPrep packs against LifeCurriculum strict v2 & quality gates."
    )
    parser.add_argument(
        "--packs-dir",
        type=Path,
        default=DEFAULT_PACKS_DIR,
        help=f"EmergencyPrep packs directory (default: {DEFAULT_PACKS_DIR}).",
    )
    parser.add_argument(
        "--life-curriculum-dir",
        type=Path,
        default=DEFAULT_LIFE_CURRICULUM_DIR,
        help=f"Path to LifeCurriculum repository (default: {DEFAULT_LIFE_CURRICULUM_DIR}).",
    )
    parser.add_argument(
        "--ring",
        type=int,
        choices=[1, 2, 3],
        default=None,
        help="Validate a single ring pack (ep-ring-N) instead of all packs in --packs-dir.",
    )
    parser.add_argument(
        "--require-lc-engine",
        action="store_true",
        help="Fail if live LifeCurriculum lc_engine cannot be imported from --life-curriculum-dir.",
    )
    parser.add_argument(
        "--skip-coinstall",
        action="store_true",
        help="Skip co-install validation alongside lifeCurriculum/packs.",
    )
    args = parser.parse_args(argv)

    try:
        engine = EngineHandle(args.life_curriculum_dir, require_lc=args.require_lc_engine)
    except RuntimeError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    pack_dirs, disc_errors = discover_target_pack_dirs(args.packs_dir, args.ring)
    if disc_errors:
        print("EmergencyPrep Validation Report")
        print("===============================")
        print(f"Engine          : {engine.note}")
        print(f"Packs directory : {args.packs_dir}")
        print(f"\nValidation FAILED ({len(disc_errors)} error(s)):")
        for idx, err in enumerate(disc_errors, start=1):
            print(f"  {idx}. {err}")
        return 1

    all_errors: list[str] = []

    # 1. Raw disk files, metadata, SVGs, editorial & quality gates
    disk_errors, stats = check_disk_files_and_quality(pack_dirs, engine)
    all_errors.extend(disk_errors)

    # Habit-budget contract check (AGENTS.md & docs/CONTRACTS.md)
    found_habits = set(stats["habits"])
    unexpected_habits = sorted(found_habits - EXPECTED_HABIT_SKILLS)
    if unexpected_habits:
        all_errors.append(
            f"[habits] unexpected skill_type='habit' skill(s): {unexpected_habits} (expected only {sorted(EXPECTED_HABIT_SKILLS)})"
        )
    if "ep-ring-2" in {p.name for p in pack_dirs}:
        missing_habits = sorted(EXPECTED_HABIT_SKILLS - found_habits)
        if missing_habits:
            all_errors.append(
                f"[habits] expected Type-B habit skill(s) missing: {missing_habits}"
            )

    # 2. Standalone check for each target pack
    standalone_errors = check_standalone_packs(pack_dirs, engine)
    all_errors.extend(standalone_errors)

    # 3. Combined EmergencyPrep check (always run across target packs; if --ring is omitted, checks all rings together)
    combined_errors, combined_summary = check_combined_ep(pack_dirs, engine)
    all_errors.extend(combined_errors)

    # 4. Co-install check alongside lifeCurriculum/packs
    coinstall_status = "skipped (--skip-coinstall)"
    if not args.skip_coinstall:
        coinstall_errors, coinstall_status = check_coinstall_with_life_curriculum(pack_dirs, engine)
        all_errors.extend(coinstall_errors)

    # Print structured report
    print("EmergencyPrep Validation Report")
    print("===============================")
    print(f"Engine          : {engine.note}")
    print(f"Scope           : {'Ring ' + str(args.ring) if args.ring else 'All present packs'} ({', '.join(p.name for p in pack_dirs)})")
    print(f"Domains / Skills: {stats['domains']} domains · {stats['skills']} skills ({len(stats['habits'])} habits)")
    if stats["ring1_roots"]:
        print(f"Ring 1 Roots    : {len(stats['ring1_roots'])} Day-1 unlocked capability roots")
    print(f"Quizzes (v2)    : {stats['quizzes']}/{stats['domains']} domains · {stats['quiz_items']} total items")
    print(f"Resources       : {stats['resources']} total ({stats['books']} ISBN-13 verified books)")
    print(f"SVG Icons       : {stats['svgs']} custom monochrome SVGs validated")
    print(f"Co-Install Test : {coinstall_status}")

    if all_errors:
        # Deduplicate identical error lines while preserving order
        seen: set[str] = set()
        unique_errors: list[str] = []
        for e in all_errors:
            if e not in seen:
                seen.add(e)
                unique_errors.append(e)
        print(f"\nValidation FAILED ({len(unique_errors)} error(s)):")
        for idx, err in enumerate(unique_errors, start=1):
            print(f"  {idx}. {err}")
        return 1

    print("\nValidation PASSED: 0 errors, 0 warnings.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
