"""Run app checks from the repository root in a disposable image (bash).

docker run --rm --network none -v "$PWD/container:/src:ro" \
  -v "$PWD/tests/acceptance:/acceptance:ro" -e PYTHONDONTWRITEBYTECODE=1 \
  --entrypoint sh digger-verify -ec '
    cp -rs /src/. /code/
    mv run original-run
    mkdir -p run/media/images run/media/jobs run/media/tables run/media/networks
    cp /src/run/dev.sqlite3 run/
    cp /acceptance/test_audit_improvements.py .
    python -m pytest -p no:cacheprovider -q test_audit_improvements.py --ds=DomainExplorer.settings.development
  '

For cleanup only, mount docker/web/auto_clean.sh at /repo/docker/web/auto_clean.sh
read-only in a dedicated disposable image with --tmpfs /code. For stack checks set DIGGER_REPO
and DIGGER_NGINX to the test checkout and its local nginx URL.
"""
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timedelta
from html import escape
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import UUID, uuid4

import pytest

ROOT = Path(os.getenv("DIGGER_REPO", "/repo"))
TP53 = "ENST00000269305"
IDS = ["ENSG00000141510", "ENSG00000012048"]


def submit(client, ids=IDS):
    return client.post("/network_analysis/", {
        "option1": "1", "organism": "human", "input": "\n".join(ids)
    })


def job(client):
    response = submit(client)
    assert response.status_code == 302, "Valid network submission must redirect"
    prefix = "/vis_network/job/human/"
    assert response.url.startswith(prefix), response.url
    key = response.url[len(prefix):].rstrip("/")
    assert re.fullmatch(r"[a-f0-9-]{36}", key), f"Expected UUID job link, got {response.url}"
    assert str(UUID(key)) == key, f"Expected UUID job link, got {response.url}"
    return response.url, key


def job_file(key):
    files = [p for p in Path.cwd().rglob(f"*{key}*") if p.is_file()]
    assert len(files) == 1, f"Expected one job input before rendering, found {files}"
    return files[0]


def expired(client, url):
    response = client.get(url)
    assert response.status_code in (200, 404, 410), url
    assert re.search(rb"expired.*run .*again", response.content, re.I | re.S), url


@pytest.mark.django_db
def test_A1(client):
    probe = "<svg onload=alert(42)>"
    response = submit(client, [*IDS, probe])
    assert response.status_code == 200
    assert probe.encode() not in response.content
    assert escape(probe).encode() in response.content, "Missing escaped error probe"


@pytest.mark.django_db
def test_A2(client, settings):
    keys = [job(client)[1] for _ in range(2)]
    assert len(set(keys)) == 2, "Network job ID reused"
    for key in keys:
        path = job_file(key)
        assert not path.resolve().is_relative_to(Path(settings.MEDIA_ROOT).resolve())
        data = json.loads(path.read_bytes())
        assert all(gene in json.dumps(data) for gene in IDS), data
        assert not list(Path(settings.MEDIA_ROOT).rglob(f"*{key}*"))


@pytest.mark.django_db
def test_A3(client):
    for key in ("42", "bad-id", str(uuid4())):
        expired(client, f"/vis_network/job/human/{key}")
    url, key = job(client)
    path = job_file(key)
    data = json.loads(path.read_bytes())
    field, = [name for name in data if "creat" in name.lower()]
    original = data[field]
    for days in (30, 32):
        data[field] = (time.time() - days * 86400 if isinstance(original, (float, int))
                       else (datetime.fromisoformat(original) - timedelta(days=days)).isoformat())
        path.write_text(json.dumps(data))
        if days == 30:
            response = client.get(url)
            assert response.status_code == 200 and b"expired" not in response.content.lower()
        else:
            expired(client, url)


def fresh(code):
    result = subprocess.run([sys.executable, "-c", "import DomainExplorer.wsgi, sys\n" + code],
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


def test_A7():
    fresh("for name in ('domain.Process.load_data', 'domain.nease.load'):\n"
          "    assert name in sys.modules, name")


def test_A8():
    fresh("""
from domain.Process.load_data import DomainG_all
from domain.nease import load
for species in ('human', 'mouse'):
    graph = DomainG_all[species]
    assert graph.number_of_edges() > 0
    assert any(value is graph or (isinstance(value, dict) and value.get(species) is graph)
               for value in vars(load).values()), f'No shared NEASE graph for {species}'
""")


@pytest.mark.django_db
def test_A10(client):
    from django.db import connection
    from django.test.utils import CaptureQueriesContext
    with CaptureQueriesContext(connection) as queries:
        response = client.get(f"/ID/human/{TP53}")
    assert response.status_code == 200 and TP53.encode() in response.content
    assert len(queries) <= 30, f"TP53 used {len(queries)} queries"


def nginx(path, **kwargs):
    base = os.getenv("DIGGER_NGINX")
    if not base:
        pytest.skip("Set DIGGER_NGINX to the local acceptance stack URL")
    try:
        return urlopen(Request(base.rstrip("/") + path, **kwargs), timeout=120)
    except HTTPError as error:
        return error


def test_A12():
    with nginx("/", headers={"Accept-Encoding": "gzip"}) as response:
        assert response.status == 200
        assert response.headers.get_content_type() == "text/html"
        assert response.headers.get("Content-Encoding") == "gzip"


@pytest.mark.django_db
def test_A13():
    from domain.test_nease import GOLDEN, info_tables, summarize
    actual = summarize(info_tables("Standard.tsv", "human", "Standard", 1))
    assert actual == json.loads(Path(GOLDEN).read_text())


def test_A16():
    harness = ROOT / ".claude/skills/verify-repo/scripts/harness.sh"
    if not harness.exists() or not Path("/var/run/docker.sock").exists():
        pytest.skip("Run separately on the harness host with /repo mounted and Docker available")
    subprocess.run(["bash", harness], cwd=ROOT, check=True)


def test_A17():
    if not os.getenv("DIGGER_NGINX"):
        pytest.skip("Requires nginx and seeded legacy media")
    for folder in ("jobs", "tables", "networks"):
        directory = Path("run/media") / folder
        files = [p for p in directory.glob("*") if re.match(r"^\d+\.", p.name)]
        assert files, f"Seed legacy numeric files in {directory} shared with nginx"
        for path in files:
            with nginx("/" + path.relative_to("run").as_posix()) as response:
                assert response.status == 404, path


@pytest.mark.django_db
def test_A19(client, settings):
    url, key = job(client)
    assert "human" in json.dumps(json.loads(job_file(key).read_bytes()))
    assert client.get(url).status_code == 200

    def downloads():
        return {p: (p.stat().st_mtime_ns, p.read_bytes())
                for p in Path(settings.MEDIA_ROOT).rglob(f"*{key}*") if p.is_file()}

    before = downloads()
    assert before, "Valid human job produced no downloads"
    expired(client, url.replace("/human/", "/mouse/"))
    assert downloads() == before


def test_A22():
    fresh("""
from django.db import connections
for db in connections.all(initialized_only=True):
    assert db.connection is None, f'{db.alias} already connected before fork'
""")


@pytest.fixture
def cleanup_root(tmp_path):
    root = Path("/code")
    if not os.path.ismount(root) or any(root.iterdir()):
        pytest.skip("Requires empty disposable --tmpfs /code")
    yield root
    import shutil
    for path in root.iterdir():
        shutil.move(path, tmp_path / path.name)


def cleanup_tree(tmp_path, eternal=True):
    if not Path("/.dockerenv").exists() or not ROOT.exists():
        pytest.skip("Cleanup requires disposable digger-verify with /repo mounted read-only")
    script = tmp_path / "auto_clean.sh"
    script.write_bytes((ROOT / "docker/web/auto_clean.sh").read_bytes())
    keep = set()

    def seed(name, days, retained):
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("{}")
        stamp = time.time() - days * 86400
        os.utime(path, (stamp, stamp))
        if retained:
            keep.add(path)

    for days, folder in zip((0, 7, 31, 186), ("zero_days", "seven_days", "thirtyone_days", "onehundredeightysix_days")):
        seed(f"nease_events/{folder}/old-{days}.pkl", days + 2, False)
        if days:
            seed(f"nease_events/{folder}/young-{days}.pkl", days - 1, True)
    for age in (30, 32):
        key = uuid4()
        seed(f"jobs/{key}.json", age, age < 31)
        seed(f"media/tables/{key}.csv", age, age < 31)
    seed("media/old.csv", 188, False)
    seed("media/new.csv", 185, True)
    if eternal:
        key = uuid4()
        seed(f"nease_events/eternal/{key}.pkl", 400, True)
        seed(f"media/{key}.csv", 400, True)
        seed(f"media/plots/{key}/nested/plot.png", 400, True)
    return keep


def files(root):
    return {p for p in root.rglob("*") if p.is_file() and p.name != "auto_clean.sh"}


def clean(root, *args):
    return subprocess.run(["bash", "auto_clean.sh", *args], cwd=root,
                          capture_output=True, text=True, timeout=60)


def test_A4(cleanup_root):
    keep = cleanup_tree(cleanup_root)
    result = clean(cleanup_root)
    assert result.returncode == 0, result.stderr
    assert files(cleanup_root) == keep


def test_A5(cleanup_root):
    cleanup_tree(cleanup_root)
    before = files(cleanup_root)
    preview = clean(cleanup_root, "--dry-run")
    assert preview.returncode == 0, preview.stderr
    assert files(cleanup_root) == before
    result = clean(cleanup_root)
    assert result.returncode == 0, result.stderr
    removed = before - files(cleanup_root)
    assert removed, "Cleanup removed none of the expired fixtures"
    listed = {p for p in before if str(p.relative_to(cleanup_root)) in preview.stdout}
    assert listed == removed


def test_A18(cleanup_root):
    cleanup_tree(cleanup_root, eternal=False)
    before = files(cleanup_root / "media")
    result = clean(cleanup_root)
    assert result.returncode != 0, "Missing eternal directory must abort cleanup"
    assert files(cleanup_root / "media") == before


def test_A6():
    if not os.getenv("DIGGER_NGINX"):
        pytest.skip("Requires a running local Compose test stack")
    compose = ["docker", "compose"]
    services = json.loads(subprocess.check_output(
        [*compose, "config", "--format", "json"], cwd=ROOT
    ))["services"]
    pg, = [s for s in services.values() if any(
        p["target"] == 5432 for p in s.get("ports", [])
    )]
    assert [(p.get("host_ip"), str(p["published"])) for p in pg["ports"]
            if p["target"] == 5432] == [("127.0.0.1", "5461")]
    assert services["nginx"]["image"] == "nginx:1.30.9"
    config = subprocess.check_output(
        [*compose, "exec", "-T", "nginx", "nginx", "-T"], cwd=ROOT, text=True
    )
    assert re.search(r"(?m)^\s*client_max_body_size\s+105m;", config)
    header = b'--audit\r\nContent-Disposition: form-data; name="file"; filename="test.tsv"\r\n\r\n'
    end = b"\r\n--audit--\r\n"
    for size in (100_000_000, 110_000_000 - len(header) - len(end)):
        body = header + bytes(size) + end
        with nginx("/network_analysis/", data=body, headers={
            "Content-Type": "multipart/form-data; boundary=audit"
        }) as response:
            if size == 100_000_000:
                assert response.status < 500 and response.status != 413
            else:
                assert response.status == 413, "110,000,000 bytes is below nginx 105m"


def test_A9():
    pytest.skip("Missing pre-change PSS and per-worker warmup workload with PID logging")


def test_A11():
    pytest.skip("Missing pre-change page snapshots and fixed 100-gene input")


def test_A14():
    pytest.skip("No documented saved-object access or predicted interaction settings")


def test_A15():
    pytest.skip("Missing legacy run file and matching pathway table")


def test_A20():
    pytest.skip("No documented save, reload and pathway analysis interface for both species")


def test_A21():
    pytest.skip("No documented eviction trigger or settings for overlapping predicted runs")
