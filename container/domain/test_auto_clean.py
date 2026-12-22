import os
import subprocess
import time
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "docker/web/auto_clean.sh"
RUN = "11111111-1111-4111-8111-111111111111"

pytestmark = [pytest.mark.fast, pytest.mark.skipif(not SCRIPT.exists(), reason="docker/ is not part of the app image")]


def add(root, name, days):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("x")
    os.utime(path, (time.time() - days * 86400 - 60,) * 2)
    return path


def clean(root, *args):
    return subprocess.run(["bash", SCRIPT, *args], env={**os.environ, "DIGGER_ROOT": str(root)},
                          capture_output=True, text=True)


@pytest.fixture
def root(tmp_path):
    (tmp_path / "nease_events/eternal").mkdir(parents=True)
    return tmp_path


def test_dry_run_lists_exactly_what_a_real_run_deletes(root):
    add(root, f"nease_events/eternal/{RUN}.pkl", 400)
    keep = [add(root, *item) for item in [
        ("nease_events/seven_days/a.pkl", 7), ("nease_events/onehundredeightysix_days/b.pkl", 186),
        ("run/jobs/a.json", 31), ("run/media/jobs/tables/a.csv", 31), ("run/media/images/a.jpg", 186),
        ("run/media/README", 400),
        (f"run/media/images/{RUN}_thumb.jpg", 400), (f"run/media/nease_tables/{RUN}_path_x.csv", 400)]]
    old = [add(root, *item) for item in [
        ("nease_events/zero_days/a.pkl", 1), ("nease_events/seven_days/c.pkl", 8),
        ("nease_events/thirtyone_days/d.pkl", 32), ("nease_events/onehundredeightysix_days/e.pkl", 187),
        ("run/jobs/b.json", 32), ("run/media/jobs/12.txt", 32), ("run/media/jobs/networks/b.sif", 32),
        ("run/media/table 2/b c.csv", 187)]]
    preview = clean(root, "--dry-run")
    assert preview.returncode == 0 and all(path.exists() for path in keep + old)
    real = clean(root)
    assert real.returncode == 0 and real.stdout == preview.stdout
    assert all(path.exists() for path in keep) and not any(path.exists() for path in old)
    assert {line for line in real.stdout.splitlines() if not line.endswith("days:")} == {str(path) for path in old}


@pytest.mark.parametrize("problem", ["missing", "unreadable", "unreadable subfolder"])
def test_nothing_is_deleted_without_the_eternal_folder(root, problem):
    old = [add(root, "run/media/images/a.jpg", 400), add(root, "nease_events/seven_days/a.pkl", 400)]
    eternal = root / "nease_events/eternal"
    if problem == "missing":
        eternal.rmdir()
    else:
        if os.geteuid() == 0:
            pytest.skip("root can read every folder")
        blocked = eternal if problem == "unreadable" else eternal / "sub"
        blocked.mkdir(exist_ok=True)
        blocked.chmod(0)
    result = clean(root)
    if problem != "missing":
        blocked.chmod(0o700)
    assert result.returncode == 1 and "nothing was deleted" in result.stderr
    assert all(path.exists() for path in old)


def test_unknown_option_deletes_nothing(root):
    old = add(root, "run/media/images/a.jpg", 400)
    assert clean(root, "--dryrun").returncode == 2
    assert old.exists()


@pytest.mark.parametrize("folder", ["nested", "linked"])
def test_eternal_runs_in_nested_and_linked_folders_are_protected(root, folder):
    eternal = root / "nease_events/eternal"
    if folder == "linked":
        eternal.rmdir()
        (root / "disk").mkdir()
        eternal.symlink_to(root / "disk")
    add(root, f"nease_events/eternal/{'sub/' if folder == 'nested' else ''}{RUN}.pkl", 400)
    keep, old = add(root, f"run/media/images/{RUN}.jpg", 400), add(root, "run/media/images/a.jpg", 400)
    assert clean(root).returncode == 0
    assert keep.exists() and not old.exists()


@pytest.mark.parametrize("problem", ["file", "dangling link"])
def test_nothing_is_deleted_if_the_eternal_folder_was_replaced(root, problem):
    eternal, old = root / "nease_events/eternal", add(root, "run/media/images/a.jpg", 400)
    eternal.rmdir()
    if problem == "file":
        eternal.write_text("x")
    else:
        eternal.symlink_to(root / "nowhere")
    result = clean(root)
    assert result.returncode == 1 and "nothing was deleted" in result.stderr
    assert old.exists()
