import os
import sys

import pytest

# Repo root is the parent of tests/. Add src/ so `import warehouse` works
# even without installing the package (belt-and-suspenders with pip install -e).
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))


@pytest.fixture
def mp():
    """Return a resolver for map paths, e.g. mp('small')."""
    def _mp(name):
        return os.path.join(ROOT, "maps", f"warehouse_{name}.txt")
    return _mp
