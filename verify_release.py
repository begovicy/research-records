"""Run the data-free reproduction suite without modifying archived results."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
STUDY_ROOT = ROOT / "studies"
STUDIES = ("R003-adjoint-precision", "R004-predictive-compression-audit")
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timeout", type=int, default=120, help="Seconds allowed per subprocess")
    args = parser.parse_args()
    if args.timeout < 1:
        parser.error("--timeout must be positive")
    import numpy
    if numpy.__version__ != "2.4.6":
        parser.error("Install requirements.txt first (NumPy 2.4.6)")
    env = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
    records = []
    # Copy only the required files. Every experiment writes within the disposable copy.
    with tempfile.TemporaryDirectory(prefix=".verify-", dir=ROOT) as td:
        work = Path(td)
        for name in STUDIES:
            target = work / name
            target.mkdir()
            for f in ("experiment.py", "results.json"):
                shutil.copy2(STUDY_ROOT / name / f, target / f)
        shutil.copy2(STUDY_ROOT / STUDIES[0] / "audit.py", work / STUDIES[0] / "audit.py")
        for name in STUDIES:
            saved = STUDY_ROOT / name / "results.json"
            before = hashlib.sha256(saved.read_bytes()).hexdigest()
            expected = json.loads(saved.read_text(encoding="utf-8"))
            subprocess.run([sys.executable, str(work / name / "experiment.py")],
                           cwd=work, env=env, check=True, timeout=args.timeout,
                           stdout=subprocess.DEVNULL)
            actual = json.loads((work / name / "results.json").read_text(encoding="utf-8"))
            if expected != actual:
                raise RuntimeError(f"{name}: archived result mismatch")
            if hashlib.sha256(saved.read_bytes()).hexdigest() != before:
                raise RuntimeError(f"{name}: archive changed")
            records.append({"study": name, "exact_json_match": True, "scientific_gate": actual["gate_pass"]})
        subprocess.run([sys.executable, str(work / STUDIES[0] / "audit.py")],
                       cwd=work, env=env, check=True, timeout=args.timeout,
                       stdout=subprocess.DEVNULL)
        audit = json.loads((work / STUDIES[0] / "audit.json").read_text(encoding="utf-8"))
        if not audit["verified"]:
            raise RuntimeError("Independent R003 audit failed")
    print(json.dumps({"verified": True, "numpy": numpy.__version__, "studies": records,
                      "r003_independent_audit": True,
                      "scope": "Two synthetic, data-free studies; not the full suite or a scientific advancement gate."},
                     indent=2))
if __name__ == "__main__":
    main()
