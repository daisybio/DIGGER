"""CRAP score per function: cc^2 * (1 - coverage)^3 + cc, using coverage.py JSON and radon."""
import argparse, json, sys
from pathlib import Path

try:
    from radon.complexity import cc_visit
except ImportError:
    sys.exit("crap.py needs radon: pip install radon")


def functions(path):
    for block in cc_visit(Path(path).read_text()):
        if hasattr(block, "methods"):
            for m in block.methods:
                yield f"{block.name}.{m.name}", m.complexity
        else:
            yield block.name, block.complexity


def coverage_of(file_cov, name):
    fn = file_cov.get("functions", {}).get(name)
    summary = fn["summary"] if fn else file_cov["summary"]
    return summary["percent_covered"] / 100


ap = argparse.ArgumentParser()
ap.add_argument("--cov", required=True)
ap.add_argument("--files", nargs="*")
ap.add_argument("--crap-max", type=float, default=30)
ap.add_argument("--cc-max", type=int, default=10)
ap.add_argument("--baseline")
ap.add_argument("--write-baseline")
a = ap.parse_args()

cov = json.loads(Path(a.cov).read_text())["files"]
targets = a.files if a.files else list(cov)
rows = []
for f in targets:
    if not f.endswith(".py") or not Path(f).exists():
        continue
    file_cov = cov.get(f, {"summary": {"percent_covered": 0.0}})
    for name, cc in functions(f):
        c = coverage_of(file_cov, name)
        rows.append({"id": f"{f}::{name}", "cc": cc, "coverage": round(c, 3), "crap": round(cc * cc * (1 - c) ** 3 + cc, 1)})

if a.write_baseline:
    Path(a.write_baseline).parent.mkdir(parents=True, exist_ok=True)
    Path(a.write_baseline).write_text(json.dumps({r["id"]: r["crap"] for r in rows}, indent=1))
    print(f"baseline: {len(rows)} functions")
    sys.exit(0)

grandfathered = json.loads(Path(a.baseline).read_text()) if a.baseline and Path(a.baseline).exists() else {}
bad = [r for r in rows
       if (r["crap"] > a.crap_max or r["cc"] > a.cc_max) and r["crap"] > grandfathered.get(r["id"], -1)]
print(json.dumps({"functions_checked": len(rows), "violations": bad}, indent=1 if bad else None))
if bad:
    print("Each violation: lower complexity (extract helpers) or add tests that cover it.", file=sys.stderr)
sys.exit(1 if bad else 0)
