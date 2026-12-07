import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pytest

from probeblock.core import reset_state


@pytest.fixture(autouse=True)
def _isolate_probeblock_registry():
    # The test lambdas build several short-lived ProbeBlock facades per case
    # and reuse site names across cases; give every test a clean shared graph.
    reset_state()
    yield
    reset_state()
