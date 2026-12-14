import json
import os
import re
import subprocess
from pathlib import Path
from urllib.request import urlretrieve
from uuid import uuid4
from zipfile import ZipFile

import pytest


ROOT = Path(__file__).resolve().parents[2]
VERIFY = ROOT / ".claude/skills/verify-repo/scripts"
ARCHIVES = "https://zenodo.org/records/14770005/files"
PRODUCTION = "DomainExplorer.settings.production"
WEB_ENV = {
    "DJANGO_SETTINGS_MODULE": PRODUCTION,
    "DEBUG": "False",
    "BASE_URL": "https://example.test",
    "HIPPIE_HANDOFF_SECRET": "acceptance-only-secret-for-local-tests",
}


def command(*args, env=None, timeout=1800, include_stderr=False):
    try:
        result = subprocess.run(
            args, cwd=ROOT, env=env, text=True, capture_output=True, timeout=timeout
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        pytest.fail(f"{args[0]} could not complete: {exc}")
    assert result.returncode == 0, (
        f"{args[:3]} exited {result.returncode}\n{result.stdout}\n{result.stderr}"
    )
    return result.stdout + result.stderr if include_stderr else result.stdout


def assert_tests_passed(output):
    assert re.search(r"\b[1-9]\d* passed\b", output), (
        f"No nonzero pytest pass count reported:\n{output}"
    )


@pytest.fixture(scope="session")
def web_image():
    tag = f"digger-acceptance:{uuid4().hex}"
    command("docker", "build", "--tag", tag, "docker/web")
    try:
        yield tag
    finally:
        command("docker", "image", "rm", tag)


@pytest.fixture(scope="session")
def archive_mounts(tmp_path_factory):
    downloads = tmp_path_factory.mktemp("published-datasets")
    mounts = []
    for archive, destination in (
        ("data.zip", "domain"),
        ("nease_data.zip", "domain/nease"),
    ):
        source = downloads / archive
        data_dir = downloads / source.stem
        urlretrieve(f"{ARCHIVES}/{archive}", source)
        with ZipFile(source) as published:
            published.extractall(data_dir)
        assert (data_dir / "data").is_dir(), f"{archive} has no top-level data folder"
        mounts.extend(("--volume", f"{data_dir / 'data'}:/code/{destination}/data:ro"))
    return mounts


def image_python(image, *args, options=(), include_stderr=False):
    return command(
        "docker", "run", "--rm", *options, "--entrypoint", "python", image, *args,
        include_stderr=include_stderr,
    )


@pytest.fixture
def manage(web_image, archive_mounts, tmp_path):
    run = tmp_path / "run"
    run.mkdir()
    run.chmod(0o777)
    options = [
        "--workdir", "/code",
        "--volume", f"{ROOT / 'container'}:/code:ro",
        "--volume", f"{run}:/code/run",
        "--env", "PYTHONDONTWRITEBYTECODE=1",
        *archive_mounts,
    ]
    for key, value in WEB_ENV.items():
        options.extend(("--env", f"{key}={value}"))

    def run_manage(*args, network=None, python_args=(), include_stderr=False):
        network_options = ("--network", network) if network else ()
        return image_python(
            web_image, *python_args, "manage.py", *args,
            options=(*options, *network_options), include_stderr=include_stderr,
        )

    return run_manage


def test_A1(web_image):
    output = image_python(
        web_image, "-c",
        "import sys; from importlib.metadata import version; "
        "print('.'.join(map(str, sys.version_info[:2]))); "
        "print(*(version(name) for name in ('Django', 'pandas', 'SQLAlchemy')))",
    )
    from packaging.version import Version

    python, django, pandas, sqlalchemy = output.split()
    assert python == "3.12"
    assert Version("5.2.20") <= Version(django) < Version("5.3")
    assert Version(pandas).release[:2] == (2, 3)
    assert Version(sqlalchemy).release[:2] == (2, 0)
    image_python(web_image, "-m", "pip", "check")


def test_A2(web_image):
    from packaging.specifiers import SpecifierSet
    from packaging.utils import canonicalize_name

    packages = json.loads(image_python(
        web_image, "-m", "pip", "--disable-pip-version-check", "list", "--format=json"
    ))
    installed = {canonicalize_name(row["name"]): row["version"] for row in packages}
    alerts = command(
        "gh", "api", "--paginate",
        "repos/daisybio/DIGGER/dependabot/alerts?state=open&per_page=100",
        "--jq", ".[] | @json",
    )
    violations = []
    for line in alerts.splitlines():
        alert = json.loads(line)
        vulnerability = alert["security_vulnerability"]
        package = vulnerability["package"]
        name = canonicalize_name(package["name"])
        if package["ecosystem"] != "pip" or name not in installed:
            continue
        affected = vulnerability["vulnerable_version_range"]
        if SpecifierSet(affected).contains(installed[name], prereleases=True):
            violations.append(f"alert #{alert['number']}: {name}=={installed[name]} ({affected})")
    for name in sorted(installed.keys() & {"kaleido", "pickle5", "chardet"}):
        violations.append(f"removed dependency still installed: {name}=={installed[name]}")
    assert not violations, "\n".join(violations)


def test_A3(manage):
    code = (
        "import runpy, sys, warnings;"
        "from django.utils.deprecation import RemovedInDjango60Warning;"
        "warnings.simplefilter('error', RemovedInDjango60Warning);"
        "sys.argv = sys.argv[1:];"
        "runpy.run_path('manage.py', run_name='__main__')"
    )
    output = manage("check", python_args=("-c", code), include_stderr=True)
    assert "System check identified no issues" in output, output


def test_A4():
    for script in ("fast.sh", "harness.sh"):
        assert_tests_passed(command("bash", VERIFY / script, include_stderr=True))


def test_A5():
    golden = "container/domain/test_files/golden/standard_human.json"
    baseline = command("git", "show", f"master:{golden}")
    assert (ROOT / golden).read_bytes() == baseline.encode(), f"{golden} differs from master"
    env = os.environ.copy()
    env.pop("UPDATE_GOLDEN", None)
    output = command(
        "bash", VERIFY / "dpython.sh", "-m", "pytest", "-q",
        "domain/test_nease.py", "-m", "fast", env=env, include_stderr=True,
    )
    assert_tests_passed(output)
    assert (ROOT / golden).read_bytes() == baseline.encode(), f"{golden} was rewritten"


def test_A6():
    output = command(
        "bash", VERIFY / "dpython.sh", "-m", "pytest", "-q",
        "domain/test_pages.py", "domain/test_handoff.py", "domain/test_settings_guard.py",
        include_stderr=True,
    )
    assert_tests_passed(output)
    assert not re.search(r"\b[1-9]\d* (?:skipped|deselected|xfailed|xpassed)\b", output), output


def test_A7(manage):
    manage(
        "shell", "--verbosity", "0", "-c",
        "import domain.Process.load_data; import domain.nease.load",
    )


def test_A8(manage):
    database = json.loads(manage(
        "shell", "--verbosity", "0", "-c",
        "import json; from django.conf import settings; "
        "db = settings.DATABASES['default']; "
        "print(json.dumps({key: db.get(key) for key in "
        "('ENGINE', 'HOST', 'PORT', 'NAME', 'USER', 'PASSWORD')}))",
    ))
    assert database["ENGINE"] == "django.db.backends.postgresql"
    assert database["HOST"] and database["NAME"] and database["USER"], (
        "Production settings must identify the Postgres host, database and user"
    )
    port = str(database["PORT"] or 5432)
    if database["PASSWORD"]:
        auth = f"POSTGRES_PASSWORD={database['PASSWORD']}"
    else:
        auth = "POSTGRES_HOST_AUTH_METHOD=trust"
    name = f"digger-acceptance-{uuid4().hex}"
    command("docker", "network", "create", name)
    try:
        command(
            "docker", "create", "--name", name, "--network", name,
            "--network-alias", database["HOST"],
            "--env", f"POSTGRES_DB={database['NAME']}",
            "--env", f"POSTGRES_USER={database['USER']}",
            "--env", auth, "--env", f"PGPORT={port}",
            "postgres:16", "-p", port,
        )
        try:
            command("docker", "start", name)
            command(
                "docker", "exec", name, "sh", "-ec",
                'for attempt in $(seq 1 60); do '
                'pg_isready -h 127.0.0.1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" && exit 0; '
                'sleep 1; done; exit 1',
                timeout=70,
            )
            manage("migrate", "--noinput", network=name)
            before = manage(
                "shell", "--verbosity", "0", "-c",
                "import json; from django.db import connection; "
                "print(json.dumps(connection.introspection.table_names()))",
                network=name,
            )
            before = json.loads(before)
            manage("import_datasets", network=name)
            manage(
                "shell", "--verbosity", "0", "-c",
                "from django.db import connection\n"
                "assert connection.vendor == 'postgresql', connection.vendor\n"
                "with connection.cursor() as cursor:\n"
                "    cursor.execute('SHOW server_version_num')\n"
                "    version = int(cursor.fetchone()[0])\n"
                "    assert 160000 <= version < 170000, version\n"
                f"    imported = set(connection.introspection.table_names()) - {set(before)!r}\n"
                "    for table in sorted(imported):\n"
                "        cursor.execute('SELECT 1 FROM ' + connection.ops.quote_name(table) + ' LIMIT 1')\n"
                "        if cursor.fetchone():\n"
                "            break\n"
                "    else:\n"
                "        raise AssertionError('No populated imported tables: ' + repr(imported))\n",
                network=name,
            )
        finally:
            command("docker", "rm", "--force", "--volumes", name)
    finally:
        command("docker", "network", "rm", name)


def postgres_volume(compose):
    pgdata = [
        mount for mount in compose["services"]["db"]["volumes"]
        if mount["target"].rstrip("/") == "/var/lib/postgresql/data"
    ]
    assert len(pgdata) == 1 and pgdata[0]["type"] == "volume", pgdata
    return compose["volumes"][pgdata[0]["source"]]


def test_A9(tmp_path):
    baseline = tmp_path / "docker-compose.yml"
    baseline.write_text(command("git", "show", "master:docker-compose.yml"))
    configs = []
    for path in (ROOT / "docker-compose.yml", baseline):
        configs.append(json.loads(command(
            "docker-compose", "--project-name", "digger-acceptance",
            "--project-directory", ROOT, "--env-file", "/dev/null", "-f", path,
            "config", "--no-env-resolution", "--format", "json",
        )))
    current, old = configs
    assert current["services"]["db"]["image"] == "postgres:16"
    volume = postgres_volume(current)
    assert not volume.get("external"), volume
    assert volume["name"] != postgres_volume(old)["name"], "Postgres 16 reuses the Postgres 12 volume"
    runbook = ROOT / "docs/work/dependency-upgrade/POSTGRES-RUNBOOK.md"
    assert runbook.is_file() and runbook.stat().st_size, f"Missing PostgreSQL runbook: {runbook}"


def test_A10():
    output = command(
        "bash", VERIFY / "harness.sh", "--mutation", "--base", "master", include_stderr=True
    )
    assert re.search(
        r"\b(?:[1-9]\d*\s+(?:evaluated|killed|survived)|"
        r"(?:evaluated|killed|survived)(?:\s*[:=]\s*|\s+)[1-9]\d*)\b",
        output, re.IGNORECASE,
    ), f"No evaluated mutants reported:\n{output}"
    assert re.search(r"\b(?:mutation|kill) score\b", output, re.IGNORECASE), (
        f"No mutation score reported:\n{output}"
    )
