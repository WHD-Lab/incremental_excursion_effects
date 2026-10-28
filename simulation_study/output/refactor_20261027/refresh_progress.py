"""Read execution receipts and refresh the bundle's durable progress inventory."""
from pathlib import Path
import datetime
import json

BUNDLE = Path(__file__).resolve().parent
plan = json.loads((BUNDLE / "plan.json").read_text())
for family in plan["families"]:
    name = family["id"]
    candidates = [BUNDLE / "receipts" / f"{name}.json",
                  BUNDLE / "comparisons" / f"{name}.execution.json",
                  BUNDLE / "logs" / f"{name}.execution.json"]
    for path in sorted(candidates, key=lambda p: p.stat().st_mtime if p.exists() else 0,
                       reverse=True):
        if not path.exists():
            continue
        receipt = json.loads(path.read_text())
        status = receipt.get("status", "unknown")
        family["status"] = "completed" if status == "complete" else status
        family["execution_receipt"] = str(path.relative_to(BUNDLE))
        comparison = BUNDLE / "comparisons" / f"{name}.json"
        if comparison.exists():
            family["comparison"] = str(comparison.relative_to(BUNDLE))
        break
plan["last_checked_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
pending = BUNDLE / "plan.pending"
pending.write_text(json.dumps(plan, indent=2) + "\n")
pending.replace(BUNDLE / "plan.json")
for family in plan["families"]:
    print(f"{family['id']:28} {family['status']}")
