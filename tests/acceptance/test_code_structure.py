"""Run serially in digger-verify with a disposable /code as in test_audit_improvements.
Mount the checkout at /repo (including git history), copy this file into /code
and use development settings. A8 needs production settings in a separate run.
A20 needs a harness-capable checkout. Never set UPDATE_GOLDEN.
DIGGER_BASELINE points to JSON keyed by queries, browser, pages, search and
classic. Each array contains request cases from 941c095. Use lowercase HTTP
methods and relative URLs. A10 expects a temporary third page dataset and
matching database tables in the disposable app, without a NEASE directory.
"""
import ast
import base64
import hashlib
import json
import os
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import urlopen

import pytest

ROOT = Path(os.getenv("DIGGER_REPO", "/repo"))
DOMAIN = ROOT / "container/domain"
PROCESS = DOMAIN / "Process"
GOLDEN = "container/domain/test_files/golden"
BASE = "941c095"


def run(*args, cwd=ROOT):
    env = os.environ.copy()
    env.pop("UPDATE_GOLDEN", None)
    result = subprocess.run(args, cwd=cwd, env=env, text=True, capture_output=True)
    assert result.returncode == 0, (args, result.stdout[-3000:], result.stderr[-3000:])
    return result.stdout


def snapshots(*files):
    output = run(sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-q",
                 *files, cwd=Path.cwd())
    assert re.search(r"\b[1-9]\d* passed", output) and " skipped" not in output, output


def test_A1():
    original = run("git", "ls-tree", "-r", "--name-only", BASE, GOLDEN).splitlines()
    assert original
    assert not run("git", "diff", "--name-only", BASE, "--", *original)
    snapshots("domain/test_page_snapshots.py", "domain/test_nease.py")


def test_A2():
    new = run("git", "diff", "--diff-filter=A", "--name-only", BASE, "HEAD", "--", GOLDEN).splitlines()
    assert new, "No additional committed golden files for human and mouse"
    changes = run("git", "log", "--reverse", "--format=%H", BASE + "..HEAD", "--",
                  "container/domain", ":(exclude)**/test*", ":(exclude)**/test_files/**").splitlines()
    for path in new:
        commits = run("git", "log", "--format=%H", BASE + "..HEAD", "--", path).splitlines()
        assert len(commits) == 1, (path, commits)
        if changes:
            assert commits[0] != changes[0]
            run("git", "merge-base", "--is-ancestor", commits[0], changes[0])
    snapshots("domain", "-k", "snapshot or golden or full_enrichment")


def graph_page(nodes, edges, legacy=False):
    if legacy:
        def literal(item):
            return "{" + ", ".join(f"{key}: {json.dumps(value)}" for key, value in item.items()) + "},"
        return "<script>var nodes = [" + "".join(map(literal, nodes)) + "]; var edges = [" + "".join(map(literal, edges)) + "];</script>"
    from django.utils.html import json_script
    return json_script(nodes, "nodes") + json_script(edges, "edges")


NODES = [{"id": i, "label": str(i)} for i in range(3)]
EDGE = {"from": 0, "to": 1, "confidence": "high"}


def test_A3():
    from domain.test_page_snapshots import content

    row = "<tr><td>gene</td><td>42</td></tr>"
    def read(rows=row, edges=(EDGE,)):
        return content(f"<table>{rows}</table>" + graph_page(NODES, edges))

    expected = read()
    assert expected["rows"]
    assert read(row.replace("42", "43")) != expected
    assert read("") != expected
    assert read(edges=[]) != expected, "Removing an edge left the snapshot unchanged"
    for change in ({"to": 2}, {"confidence": "low"}):
        assert read(edges=[EDGE | change]) != expected, change


def workflow():
    path = ROOT / ".github/workflows/tests.yml"
    assert path.is_file(), f"Missing {path}"
    import yaml
    return yaml.load(path.read_text(), Loader=yaml.BaseLoader)


def test_A4():
    config = workflow()
    events = config["on"]
    assert ([events] if isinstance(events, str) else list(events)) == ["pull_request"]
    if isinstance(events, dict):
        assert not events["pull_request"], "PR filters may exclude pull requests"
    jobs = json.dumps(config["jobs"])
    assert "harness.sh" in jobs and "14770005" in jobs
    assert "--mutation" not in jobs


def test_A5():
    jobs = workflow()["jobs"]
    steps = [s for job in jobs.values() for s in job.get("steps", [])]
    saves = [i for i, s in enumerate(steps) if re.match(r"actions/cache(?:/save)?@", s.get("uses", ""))]
    assert saves, "No archive cache"
    for i in saves:
        paths = steps[i]["with"]["path"]
        assert not re.search(r"sqlite|\.db\b", paths), paths
    checks = [i for i, s in enumerate(steps) if re.search(r"(?:md5|sha\d+)sum\s+.*(?:-c\b|--check)", s.get("run", ""))]
    assert checks, "No checksum verification step"
    for i in saves:
        if "/save@" in steps[i]["uses"]:
            assert min(checks) < i, "Cache saved before verification"
    builds = [i for i, s in enumerate(steps) if re.search(r"(?:import|load)_datasets", s.get("run", ""))]
    assert builds and min(checks) <= min(builds), "Expected database import after verification"
    assert "cache-hit" not in steps[min(builds)].get("if", "")


def test_A6():
    names = """entrez_to_name_online protein_to_transcript domain_search gene_to_all_transcripts_online
    tranID_convert_online unitpr_to_Ensemble get_protein_info2 nease_domains network_example_unused.html
    code.js code2.js main.css sigma.min.js sigma.parsers.gexf.min.js sigma.parsers.json.min.js""".split()
    files = run("git", "ls-files").splitlines()
    assert not [p for p in files if not p.startswith("docs/") and
                (Path(p).name in names or p.startswith("container/domain/database/"))]
    for name in names + ["domain.database", "domain/database", "req"]:
        scope = ["container/**/process_data.py"] if name == "req" else [".", ":(exclude)docs", ":(exclude)**/test_code_structure.py"]
        match = subprocess.run(["git", "grep", "-IlwF", name, "--", *scope], cwd=ROOT, capture_output=True)
        assert match.returncode == 1, (name, match.stdout, match.stderr)
    run(sys.executable, "manage.py", "check", cwd=Path.cwd())
    run(sys.executable, "manage.py", "collectstatic", "--noinput", cwd=Path.cwd())


def violations(paths, predicate):
    return [f"{path.name}:{node.lineno}" for path in paths
            for node in ast.walk(ast.parse(path.read_text())) if predicate(node)]


def test_A7():
    paths = (p for p in DOMAIN.rglob("*.py") if "management/commands" not in p.as_posix()
             and "tests" not in p.parts and not p.name.startswith(("test_", "tests.")))
    assert not violations(paths, lambda n: isinstance(n, ast.Call) and
                          ast.unparse(n.func) in {"print", "builtins.print"})


@pytest.mark.django_db
def test_A8(client, settings, capfd):
    import logging
    from django.core.files.uploadedfile import SimpleUploadedFile

    assert settings.SETTINGS_MODULE == "DomainExplorer.settings.production" and not settings.DEBUG
    ids = ["ENSG00000141510", "ENSG00000012048"]
    capfd.readouterr()
    logging.getLogger("domain.views").info("acceptance INFO probe")
    response = client.post("/network_analysis/", {"option1": "1", "organism": "human",
                                                  "input": "\n".join(ids)}, follow=True)
    assert response.status_code == 200 and response.redirect_chain
    log = "".join(capfd.readouterr())
    assert "acceptance INFO probe" in log
    assert all(value not in log for value in ids)
    client.post("/nease_analysis", {"organism": "human", "inputType": "Standard",
                "splicing-events-file": SimpleUploadedFile("bad.tsv", b"bad\ninvalid\n")})
    assert "Traceback (most recent call last)" in "".join(capfd.readouterr())


def test_A9():
    queries = PROCESS / "queries.py"
    assert queries.is_file()
    paths = [*PROCESS.rglob("*.py"), DOMAIN / "views.py"]
    assert not [f"{p.name}:{i}" for p in paths if p != queries
                for i, line in enumerate(p.read_text().splitlines(), 1)
                if re.search(r"read_sql|\bSELECT\b|DATABASE_ENGINE", line)]


@pytest.mark.django_db
def test_A10(client):
    from domain.nease import load
    from domain.Process.load_data import DomainG_all

    assert not violations([DOMAIN / "nease/load.py"], lambda n:
        isinstance(n, (ast.List, ast.Tuple, ast.Set)) and
        {"human", "mouse"} <= {x.value for x in n.elts if isinstance(x, ast.Constant)})
    for species in ("human", "mouse"):
        assert any(isinstance(v, dict) and v.get(species) is DomainG_all[species]
                   for v in vars(load).values()), species
    extra = os.getenv("DIGGER_EXTRA_ORGANISM")
    assert extra and extra not in ("human", "mouse"), "Supply a temporary page-only organism"
    assert extra in DomainG_all
    assert not (Path("domain/nease/data") / extra).exists()
    assert not any(isinstance(v, dict) and extra in v and v is not DomainG_all
                   for v in vars(load).values() if isinstance(v, dict) and {"human", "mouse"} <= v.keys())
    response = client.get(f"/ID/gene/{extra}/ENSG00000141510/")
    assert response.status_code == 200 and b"ENST00000269305" in response.content


def test_A13():
    assert not violations(PROCESS.rglob("*.py"), lambda n: isinstance(n, ast.Return)
                          and isinstance(n.value, ast.Tuple) and len(n.value.elts) > 3)


def test_A15():
    from domain.test_page_snapshots import content

    for legacy in (True, False):
        def read(nodes, edges):
            return content(graph_page(nodes, edges, legacy))["graph"]
        graph = read(NODES, [EDGE])
        assert graph and read(NODES, []) != graph, ("edge", legacy)
        assert read(NODES[:-1], [EDGE]) != graph, ("node", legacy)


def test_A19():
    snapshots("domain/test_nease_runs.py::test_run_saved_by_the_old_code_gives_the_same_pathway_table")


def test_A20():
    run("bash", ".claude/skills/verify-repo/scripts/harness.sh")


def recordings(kind):
    path = os.getenv("DIGGER_BASELINE")
    assert path, "Set DIGGER_BASELINE to the JSON request recordings from 941c095"
    cases = json.loads(Path(path).read_text())[kind]
    assert {case["organism"] for case in cases} == {"human", "mouse"}
    if kind != "search":
        required = {"exon", "transcript", "multiple", "network", "nease"}
        if kind != "browser":
            required.add("gene")
        for species in ("human", "mouse"):
            assert required <= {c["page"] for c in cases if c["organism"] == species}, species
    return cases


@pytest.mark.django_db
def test_A11(client):
    from sqlalchemy import event
    from sqlalchemy.engine import Engine
    from django.db import connection
    from django.test.utils import CaptureQueriesContext

    statements = []
    def count(conn, cursor, statement, *args):
        statements.append(statement)

    event.listen(Engine, "before_cursor_execute", count)
    try:
        for case in recordings("queries"):
            statements.clear()
            with CaptureQueriesContext(connection) as queries:
                response = getattr(client, case["method"])(case["url"], case.get("data", {}))
            assert response.status_code == case["status"], case
            assert len(queries) + len(statements) <= case["count"], case
    finally:
        event.remove(Engine, "before_cursor_execute", count)


def test_A12():
    snapshots("domain/test_page_snapshots.py", "domain/test_nease.py", "domain/test_nease_runs.py")




class Page(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.assets = []
        self.scripts = []
        self.in_json = False
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        url = attrs.get("src") or attrs.get("href") or ""
        if "unpkg.com/" in url:
            self.assets.append((url, attrs))
        if tag == "script" and attrs.get("type") == "application/json":
            self.in_json = True

    def handle_endtag(self, tag):
        if tag == "script":
            self.in_json = False

    def handle_data(self, data):
        if self.in_json:
            self.scripts.append(json.loads(data))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)


@pytest.mark.django_db
def test_A14(client):
    from domain.test_page_snapshots import PAGES

    assert not [p for p in DOMAIN.rglob("*.py") if not p.name.startswith("test")
                and re.search(r"\{\s*(?:id|from)\s*:", p.read_text())]
    response = client.get(PAGES["transcript_tp53"])
    assert response.status_code == 200
    context = response.context[0] if isinstance(response.context, list) else response.context
    values = context.flatten()
    probe = '''"' < </script>'''
    for key, items in values.items():
        if isinstance(items, list) and items and isinstance(items[0], dict) and "label" in items[0]:
            values[key] = [items[0] | {"label": probe}, *items[1:]]
            from django.template.loader import render_to_string
            page = Page(render_to_string(response.templates[0].name, values, request=response.wsgi_request))
            if any(isinstance(data, list) and data and isinstance(data[0], dict)
                   and data[0].get("label") == probe for data in page.scripts):
                return
    pytest.fail("No graph label survived template rendering and JSON parsing")


@pytest.mark.django_db
def test_A17(client):
    from django.template.loader import get_template
    from django.template.loader_tags import ExtendsNode, IncludeNode
    from domain.test_page_snapshots import PAGES

    parents = []
    for name in ("nease_result", "nease_result_example"):
        template = get_template(f"visualization/{name}.html").template
        parent, = template.nodelist.get_nodes_by_type(ExtendsNode)
        parents.append(parent.parent_name.token.strip("\"'"))
    assert parents[0] == parents[1]
    includes = []
    for key in ("exon", "transcript_tp53"):
        response = client.get(PAGES[key])
        assert response.status_code == 200
        includes.append({node.template.token for node in
                         response.templates[0].nodelist.get_nodes_by_type(IncludeNode)})
    assert includes[0] & includes[1], includes


@pytest.mark.django_db
def test_A18(client):
    from domain.test_page_snapshots import PAGES

    required = {"vis-network": "10.3.2", "feather-icons": "4.29.2"}
    seen = set()
    for path in [*PAGES.values(), "/nease_analysis"]:
        response = client.get(path)
        assert response.status_code == 200
        for url, attrs in Page(response.content.decode()).assets:
            match = re.match(r"https://unpkg\.com/([^@/]+)@(\d+\.\d+\.\d+)(?:/|$)", url)
            assert match, url
            package, version = match.groups()
            if package in required:
                assert version == required[package]
            assert "crossorigin" in attrs and attrs.get("integrity"), url
            with urlopen(url, timeout=30) as asset:
                body = asset.read()
            for token in attrs["integrity"].split():
                algorithm, digest = token.split("-", 1)
                assert algorithm in {"sha256", "sha384", "sha512"}
                assert base64.b64encode(hashlib.new(algorithm, body).digest()).decode() == digest, url
            seen.add(package)
    assert required.keys() <= seen


def test_A21():
    import requests

    base = os.getenv("DIGGER_PRODUCTION_URL")
    assert base, "Set DIGGER_PRODUCTION_URL to the disposable gunicorn/PostgreSQL 16 stack"
    with requests.Session() as session:
        for case in recordings("pages"):
            result = session.get(base + case["url"], timeout=120)
            assert result.status_code == 200 and case["marker"] in result.text, case
        for species, filename, kind in (("human", "Standard.tsv", "Standard"), ("mouse", "rMATS.txt", "rmats")):
            url = base + "/nease_analysis"
            session.get(url, timeout=30).raise_for_status()
            with (DOMAIN / "test_files" / filename).open("rb") as data:
                fresh = session.post(url, data={"organism": species, "inputType": kind,
                    "analysis_name": "acceptance-" + species, "csrfmiddlewaretoken": session.cookies.get("csrftoken")},
                    files={"splicing-events-file": data}, headers={"Referer": url}, timeout=300)
            assert fresh.status_code == 200 and "acceptance-" + species in fresh.text
            match = re.search(r"runId=([\w-]+)", fresh.text + " " + fresh.url)
            assert match, "Missing saved-run link"
            reopened = session.get(url, params={"runId": match[1]}, timeout=120)
            for result in (fresh, reopened):
                assert result.status_code == 200 and "acceptance-" + species in result.text
                assert re.search(r"<td\b[^>]*>\s*[^\s<]", result.text, re.I), "No filled result cell"


@pytest.mark.django_db
def test_A22(client):
    cases = recordings("search")
    for species in ("human", "mouse"):
        forms = {c["form"] for c in cases if c["organism"] == species}
        assert len(forms) == 2, species
        for form in forms:
            kinds = {c["kind"] for c in cases if c["organism"] == species and c["form"] == form}
            assert {"id", "symbol", "spaces", "version", "unknown", "ambiguous"} <= kinds
    for case in cases:
        response = getattr(client, case["method"])(case["url"], case["data"])
        assert response.status_code == case["status"], case
        if response.has_header("Location"):
            assert response["Location"] == case["location"], case
        else:
            assert case["message"] and case["message"] in response.content.decode(), case


def test_A16():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        pytest.fail("A16 requires Playwright and Chromium in the verification image")

    base = os.getenv("DIGGER_BROWSER_URL")
    assert base, "Set DIGGER_BROWSER_URL to the running branch"
    cases = recordings("browser")
    with sync_playwright() as driver:
        browser = driver.chromium.launch()
        for case in cases:
            page = browser.new_page()
            errors = []
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
            session = page.context.new_cdp_session(page)
            assert page.goto(base + case["url"]).ok
            page.wait_for_function("Boolean(window.vis && vis.Network)")
            prototype = session.send("Runtime.evaluate", {"expression": "vis.Network.prototype"})
            assert case["states"] and not case["states"][0].get("click")
            for state in case["states"]:
                if state.get("click"):
                    page.locator(state["click"]).click()
                page.evaluate("new Promise(done => requestAnimationFrame(() => requestAnimationFrame(() => done(true))))")
                instances = session.send("Runtime.queryObjects", {"prototypeObjectId": prototype["result"]["objectId"]})
                result = session.send("Runtime.callFunctionOn", {
                    "objectId": instances["objects"]["objectId"], "returnByValue": True,
                    "functionDeclaration": """function() {
                        return this.filter(n => n.canvas?.frame?.isConnected).map(n => ({
                            nodes: n.body.nodeIndices.map(id => [id, n.body.nodes[id].options.label]).sort(),
                            edges: n.body.edgeIndices.map(id => {
                                const e = n.body.data.edges.get(id);
                                return [e.from, e.to, e.confidence];
                            }).sort()
                        }));
                    }"""})
                # NEASE pages draw with plotly, so they have no vis-network graph.
                assert state["graphs"] or case["page"] == "nease", case["url"]
                # Chromium returns the networks of a page in any order.
                assert sorted(result["result"]["value"], key=json.dumps) == sorted(state["graphs"], key=json.dumps), case["url"]
                assert not set(errors) - set(state["errors"]), errors
            page.close()
        browser.close()


@pytest.mark.django_db
def test_A23(client, monkeypatch):
    import socket
    from urllib.parse import urlparse
    import requests

    path = os.getenv("DIGGER_BASELINE")
    assert path, "Need recorded classic requests, Enrichr responses and expected output from 941c095"
    cases = json.loads(Path(path).read_text())["classic"]
    assert {case["outcome"] for case in cases} == {"success", "failure"}

    def offline(*args, **kwargs):
        pytest.fail("Classic enrichment attempted a network connection")

    monkeypatch.setattr(socket.socket, "connect", offline)
    monkeypatch.setattr(socket, "getaddrinfo", offline)
    for case in cases:
        replies = list(case["enrichr"])
        assert replies
        def enrichr(session, request, **kwargs):
            assert "enrichr" in request.url.lower() and replies, request.url
            reply = replies.pop(0)
            assert urlparse(request.url).path == reply["path"]
            response = requests.Response()
            response.status_code = reply["status"]
            response.url = request.url
            response.request = request
            response._content = reply["body"].encode()
            return response

        monkeypatch.setattr(requests.Session, "send", enrichr)
        response = getattr(client, case["method"])(case["url"], case["data"])
        assert not replies, "Enrichr was not called as recorded"
        assert response.status_code == case["status"]
        assert response.content.decode() == case["body"]
