import sys
from pathlib import Path

# This package's bench module, which its tests import by name.
sys.path.insert(0, str(Path(__file__).parent))

collect_ignore_glob = ["jobs/*", "runs/*", "results/*", "smoke/*"]
