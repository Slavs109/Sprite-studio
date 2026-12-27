#!/usr/bin/env python3
"""Offline studio resource preflight and task routing. Never installs or runs external code."""
import argparse
import json
import re
import sys
from pathlib import Path

SKILL = "studio-resource-router"
TASKS = {"animation", "visual", "world", "assets", "performance", "playtest", "ui"}

def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))

def verify(root, profile, routes):
    if profile.get("schema_version") != 1 or routes.get("schema_version") != 1:
        raise ValueError("unsupported schema version")
    mode = profile.get("mode")
    if mode not in routes["modes"]:
        raise ValueError(f"unsupported project mode: {mode}")
    if not re.fullmatch(r"[^/]+/[^/]+", profile.get("repository", "")):
        raise ValueError("repository identifier missing")
    if not re.fullmatch(r"[0-9a-f]{40}", profile.get("inspected_commit", "")):
        raise ValueError("inspected commit missing")
    markers = profile.get("markers", [])
    if not markers or len(markers) != len(set(markers)):
        raise ValueError("missing or duplicate project markers")
    allowed_names = set(routes["engine_markers"][mode])
    has_engine = False
    for marker in markers:
        if not isinstance(marker, str):
            raise ValueError("invalid marker")
        path = root / marker
        if Path(marker).is_absolute() or not path.resolve().is_relative_to(root.resolve()) or not path.is_file():
            raise ValueError(f"project marker missing or unsafe: {marker}")
        has_engine |= path.name in allowed_names
    if not has_engine:
        raise ValueError("no engine/layout marker matches declared project mode")
    tasks = profile.get("tasks", [])
    if not tasks or len(tasks) != len(set(tasks)) or not set(tasks) <= TASKS & set(routes["modes"][mode]):
        raise ValueError("invalid or incompatible task list")
    if profile.get("default_task") not in tasks:
        raise ValueError("default task not enabled")
    for field in ("scenario", "acceptance", "native_test", "art_boundary"):
        if not isinstance(profile.get(field), str) or not profile[field].strip():
            raise ValueError(f"missing project-specific {field}")
    allow = profile.get("resource_allowlist", [])
    if len(allow) != len(set(allow)) or not set(allow) <= set(routes["resources"]):
        raise ValueError("duplicate or unknown resource in allowlist")
    eligible = {r for task in tasks for r in routes["modes"][mode][task]["resources"]}
    if not set(allow) <= eligible:
        raise ValueError("allowlist contains a resource outside enabled task routes")
    for rid, row in routes["resources"].items():
        if row["status"] != "candidate" or row["android_verified"] is not False:
            raise ValueError(f"unexpected promotion: {rid}")
        if not re.fullmatch(r"[0-9a-f]{40}", row["revision"]) or not row["license"]:
            raise ValueError(f"unpinned or unlicensed candidate: {rid}")
        if row["url"].casefold() != ("https://github.com/" + rid).casefold():
            raise ValueError(f"noncanonical resource: {rid}")
    for name in (".agents", ".claude"):
        path = root / name / "skills" / SKILL / "SKILL.md"
        if not path.is_file() or not path.resolve().is_relative_to(root.resolve()):
            raise ValueError(f"missing portable skill: {name}")
    codex = root / ".agents/skills" / SKILL / "SKILL.md"
    claude = root / ".claude/skills" / SKILL / "SKILL.md"
    if codex.read_bytes() != claude.read_bytes():
        raise ValueError("Claude/Codex skill parity drift")

def plan(profile, routes, task):
    if task == "all":
        tasks = profile["tasks"]
    else:
        if task not in profile["tasks"]:
            raise ValueError(f"task not enabled for this project: {task}")
        tasks = [task]
    result = []
    for name in tasks:
        entry = routes["modes"][profile["mode"]][name]
        eligible = [rid for rid in entry["resources"] if rid in profile["resource_allowlist"]]
        selected = [{"id": rid, **routes["resources"][rid],
                     "restriction": routes["conditional_resources"].get(rid, "Isolated review and compatibility pilot only.")}
                    for rid in eligible[:3]]
        result.append({"task": name, "guides": [routes["guides"][g] for g in entry["guides"]],
                       "native_first": entry["fallback"], "candidates_for_review": selected,
                       "additional_candidates": eligible[3:],
                       "evidence_required": ["exact before/after commit and representative input/seed",
                                             "actual matching baseline and replay",
                                             "project regression test",
                                             "visual or performance evidence when applicable",
                                             "keep/revert decision and release-gate status"]})
    return {"schema_version": 1, "repository": profile["repository"], "target_branch": profile["target_branch"],
            "inspected_commit": profile["inspected_commit"], "mode": profile["mode"],
            "scenario": profile["scenario"], "acceptance": profile["acceptance"],
            "native_test": profile["native_test"], "art_boundary": profile["art_boundary"],
            "status": "routing-validated; implementation and device evidence NOT implied",
            "policy": routes["policy"], "routes": result}

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=Path("."))
    p.add_argument("--profile", type=Path)
    p.add_argument("--routes", type=Path)
    p.add_argument("--task", choices=sorted(TASKS | {"all"}))
    p.add_argument("--check", action="store_true", help="validate profile, catalog pins and provider parity only")
    args = p.parse_args(argv)
    root = args.root.resolve()
    try:
        profile = read_json(args.profile or root / ".studio/resource-profile.json")
        routes = read_json(args.routes or root / ".studio/resource-routes.json")
        verify(root, profile, routes)
        if args.check:
            print(f"Resource preflight OK: {profile['repository']} {profile['target_branch']} ({profile['mode']})")
        else:
            print(json.dumps(plan(profile, routes, args.task or profile["default_task"]), indent=2))
        return 0
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"resource preflight failed: {exc}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())
