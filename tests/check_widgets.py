"""Regression cases for the Hyprland workspace visibility check."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "files"))
import dial

ws = [dict(id=1, windows=1), dict(id=2, windows=0)]
empty = dict(activeWorkspace={"id": 2}, specialWorkspace={"address": "", "type": "", "name": ""})
busy = dict(empty, activeWorkspace={"id": 1})
assert dial.empty_workspace([empty], ws) == 2
assert dial.empty_workspace([dict(activeWorkspace={"id": 2})], ws) == 2
assert dial.empty_workspace([dict(empty, specialWorkspace={"id": 0, "name": ""})], ws) == 2
assert (
    dial.empty_workspace([dict(empty, specialWorkspace={"id": -99, "name": "special"})], ws) is None
)
assert dial.empty_workspace([dict(empty, specialWorkspace={"name": "special:term"})], ws) is None
assert dial.empty_workspace([busy], ws) is None
assert dial.empty_workspace([empty, busy], ws) is None
assert dial.empty_workspace([empty, dict(busy, dpmsStatus=False)], ws) == 2
assert dial.empty_workspace([empty], []) is None
assert dial.empty_workspace([], ws) is None
print("OK 10 workspace visibility cases")
