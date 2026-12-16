import sys
from pathlib import Path

# This package's bench module, and the shared harness it plugs into.
sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).resolve().parents[3] / "bench")]

collect_ignore_glob = ["jobs/*", "runs/*", "results/*", "smoke/*"]
