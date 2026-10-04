"""M9a step 0.5: experiments/run.sh lets only one big model run (JEV_MODEL_RUN=1) at a time.
Logs and the lock go to a temp folder (JEV_LOG_DIR), never experiments/logs."""
import os
import subprocess
import time
from pathlib import Path

RUN = Path(__file__).resolve().parents[2] / "experiments" / "run.sh"


def run_sh(tmp_path, *cmd, model=True, wait=True):
    env = {**os.environ, "JEV_LOG_DIR": str(tmp_path), "JEV_MODEL_RUN": "1" if model else "0"}
    p = subprocess.Popen([str(RUN), "t", *cmd], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    return p.communicate(timeout=30) + (p.returncode,) if wait else p


def wait_for(path, secs=5):
    end = time.monotonic() + secs
    while not path.exists() and time.monotonic() < end:
        time.sleep(0.05)
    return path.exists()


def test_second_model_run_is_refused_and_lock_freed_after(tmp_path):
    lock = tmp_path / ".model.lock"
    first = run_sh(tmp_path, "sleep", "3", wait=False)
    try:
        assert wait_for(lock)
        _, err, code = run_sh(tmp_path, "echo", "second")
        assert code == 75 and "another model run holds" in err
        _, _, code = run_sh(tmp_path, "echo", "not a model run", model=False)   # shadow etc. still start
        assert code == 0
    finally:
        first.communicate(timeout=30)
    assert not lock.exists()
    out, _, code = run_sh(tmp_path, "echo", "third")
    assert code == 0 and "third" in out and not lock.exists()


def test_stale_lock_is_taken_over(tmp_path):
    (tmp_path / ".model.lock").write_text("999999 old 2026-01-01 00:00:00\n")   # no such pid
    out, err, code = run_sh(tmp_path, "echo", "ok")
    assert code == 0 and "stale lock" in err and "ok" in out


def test_lock_freed_when_killed(tmp_path):
    """A TERM to run.sh: bash waits for the running command (the model is still loaded), then frees the lock."""
    lock = tmp_path / ".model.lock"
    p = run_sh(tmp_path, "sleep", "3", wait=False)
    assert wait_for(lock)
    p.terminate()
    p.communicate(timeout=30)
    assert not lock.exists()
