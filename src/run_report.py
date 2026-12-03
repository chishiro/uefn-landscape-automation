from __future__ import annotations
import json
from pathlib import Path
DEFERRED = "UEFN editor and runtime, official MCP, real-machine performance, 4096x4096 remeasurement, formal Python 3.11 wheel outside CI: not verified"
def build_report(output_dir):
    directory = Path(output_dir)
    def read(name):
        path = directory / name
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None
    pipeline, verification, plan = read("pipeline.json"), read("verification.json"), read("pcg_plan.json")
    pipeline_status = pipeline.get("status", "not present") if pipeline else "not present"
    lines = ["# Pipeline Run Report", "", f"Status: **{pipeline_status}**", "", "Exit meaning: 0 means passed; 1 means failed.", "", "## Steps", "", "| Name | Status |", "| --- | --- |"]
    steps = pipeline.get("steps", {}) if pipeline else {}
    lines += [f"| {name} | {step.get('status', 'not present')} |" for name, step in steps.items()] or ["| not present | not present |"]
    lines += ["", "## Counts", "", json.dumps(pipeline.get("counts", {}) if pipeline else "not present", sort_keys=True), "", "## Verification", ""]
    lines += [f"- {name}: {'pass' if item.get('status') == 'ok' else 'fail'}" for name, item in (verification or {}).items()] or ["- not present"]
    lines += ["", "## PCG", "", str(len(plan.get("placements", []))) if plan else "not present", "", "## Deferred", "", DEFERRED, ""]
    return "\n".join(lines)
