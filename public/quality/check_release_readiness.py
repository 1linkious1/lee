#!/usr/bin/env python3
"""Read-only campus release gate: draft != final, technical != aesthetic."""
import argparse
import json
import re
import sys
from pathlib import Path

def report(data, scope=None):
    assets = data.get("tasks", []) + data.get("cross_cutting_assets", [])
    dims = data.get("dimensions", [])
    if not isinstance(dims, list) or not dims:
        raise ValueError("Missing review dimensions")
    index = {}
    for item in assets:
        aid = item.get("id")
        if not isinstance(aid, str) or not aid or aid in index:
            raise ValueError(f"Missing or duplicated asset ID: {aid}")
        index[aid] = item
    selected = list(index) if scope is None else scope
    if not selected or len(selected) != len(set(selected)):
        raise ValueError("Scope must be a nonempty, unique list of asset IDs.")
    unknown = sorted(set(selected) - set(index))
    if unknown:
        raise ValueError(f"Unknown scope IDs: {', '.join(unknown)}")
    blocked, ready = [], []
    for aid in selected:
        a = index[aid]
        reasons = []
        if a.get("status") != "pass":
            reasons.append("asset_status_not_pass")
        checks = a.get("checks") or {}
        missing = [d for d in dims if checks.get(d) != "pass"]
        if missing:
            reasons.append("dimensions_not_pass:" + ",".join(missing))
        # Reviewer names need not be public; project-scoped nicknames/IDs are sufficient.
        reviews = a.get("review_approvals") or []
        ids = {r.get("reviewer_id").strip() for r in reviews if isinstance(r, dict)
               and isinstance(r.get("reviewer_id"), str) and r.get("reviewer_id").strip()
               and r.get("decision") == "approve" and r.get("evidence_ref")}
        if len(ids) < 2:
            reasons.append("fewer_than_two_distinct_evidence_backed_approvals")
        tech = a.get("technical_validation") or {}
        if tech.get("result") != "pass" or tech.get("error_count") != 0 or not re.fullmatch(r"[0-9a-fA-F]{64}", str(tech.get("model_sha256", ""))) or not tech.get("report_ref"):
            reasons.append("missing_verified_technical_report")
        # Actual render/source comparisons needed; a conceptual preview or blank mesh alone does not qualify.
        evidence = a.get("render_evidence") or {}
        if not evidence.get("actual_render_ref") or not evidence.get("source_reference") or not evidence.get("same_scope_review_ref"):
            reasons.append("missing_actual_render_and_source_review")
        if reasons:
            blocked.append({"id": aid, "name": a.get("name", ""), "reasons": reasons})
        else:
            ready.append(aid)
    return {"base_version": data.get("base_version"), "scope": "full_registry" if scope is None else "explicit_subset",
            "selected_count": len(selected), "ready_count": len(ready), "blocked_count": len(blocked),
            "ready_ids": ready, "blocked_assets": blocked, "final_release_ready": not blocked}

def main():
    p = argparse.ArgumentParser()
    p.add_argument("review_json", type=Path)
    p.add_argument("--mode", choices=["draft","final"], default="final")
    p.add_argument("--scope-file", type=Path, help="JSON list of exact included asset IDs; omit to check entire registry.")
    p.add_argument("--json-out", type=Path)
    a = p.parse_args()
    try:
        data = json.loads(a.review_json.read_text(encoding="utf-8"))
        scope = json.loads(a.scope_file.read_text(encoding="utf-8")) if a.scope_file else None
        if scope is not None and (not isinstance(scope, list) or not all(isinstance(x,str) for x in scope)):
            raise ValueError("Scope file must contain a JSON list of string IDs")
        result = report(data, scope)
    except (ValueError, TypeError, KeyError, OSError, AttributeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 3
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if a.json_out:
        a.json_out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 2 if a.mode == "final" and not result["final_release_ready"] else 0

if __name__ == "__main__":
    sys.exit(main())
