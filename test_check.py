"""The GitHub backup alarm: silent, one alert, one reminder a day, one all-clear."""
import json
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

CHECK = Path(os.environ.get("CHECK_PY") or Path(__file__).with_name("check.py"))


def run(tmp_path, age_min):
    beat = (datetime.now(timezone.utc) - timedelta(minutes=age_min)).isoformat()
    env = dict(os.environ, VARS_JSON=json.dumps({"VM_HEARTBEAT": beat}), STALE_MIN="40", DRY="1",
               STATE_FILE=str(tmp_path / "state.json"), PYTHONIOENCODING="utf-8")
    out = subprocess.run([sys.executable, str(CHECK)], env=env, capture_output=True, encoding="utf-8", check=True).stdout
    return [line for line in out.splitlines() if line.startswith("SEND")]


def test_fresh_dead_back(tmp_path):
    assert run(tmp_path, 3) == []
    assert "DEAD" in run(tmp_path, 60)[0]
    assert run(tmp_path, 90) == []
    assert "back" in run(tmp_path, 1)[0]
    assert run(tmp_path, 1) == []


def test_one_reminder_a_day_while_down(tmp_path):
    run(tmp_path, 60)
    state = json.loads((tmp_path / "state.json").read_text())
    state["sent"] = (datetime.now(timezone.utc) - timedelta(hours=25)).isoformat()
    (tmp_path / "state.json").write_text(json.dumps(state))
    assert "still" in run(tmp_path, 1600)[0]
    assert run(tmp_path, 1610) == []
