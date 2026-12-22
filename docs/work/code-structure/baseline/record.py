"""Record query counts, page markers, search forms, classic enrichment and page times into baseline.json.

Run once with the old code: baseline.sh old python /baseline/record.py
The format is the one that tests/acceptance/test_code_structure.py reads.
"""
import json
import os
import re
import statistics
import time
from urllib.parse import urlencode, urlparse

import django

django.setup()

import requests
from django.db import connection
from django.test import Client
from django.test.utils import CaptureQueriesContext, setup_test_environment
from sqlalchemy import event
from sqlalchemy.engine import Engine

from domain.Process import network_jobs

setup_test_environment()
FILES = "/repo/container/domain/test_files"
OUTPUT = "/baseline/baseline.json"
STATISTICS = {"path": "/Enrichr/datasetStatistics", "status": 200,
              "body": json.dumps({"statistics": [{"libraryName": "KEGG_2021_Human"}, {"libraryName": "Other"}]})}
TERMS = "\n".join("\t".join(row) for row in [
    ["Term", "Overlap", "P-value", "Adjusted P-value", "Old P-value", "Old Adjusted P-value", "Odds Ratio",
     "Combined Score", "Genes"],
    ["Cell cycle & <growth>", "1/120", "0.2", "0.4", "0", "0", "1.5", "2.4", "CDK2"],
    ["Apoptosis", "2/80", "0.0001", "0.001", "0", "0", "12.5", "80.1", "TP53;CASP3"]])
PAGES = {
    "human": {"gene": ("/ID/gene/human/ENSG00000051180/", "ENST00000267868"),
              "transcript": ("/ID/human/ENST00000267868", "RAD51-201"),
              "exon": ("/ID/exon/human/ENSE00003611871/", "ENSE00003611871"),
              "multiple": ("/ID/gene/human/multiple/ENST00000269305,ENST00000267868,ENSE00003611871/", "networkNodes")},
    "mouse": {"gene": ("/ID/gene/mouse/ENSMUSG00000027323/", "ENSMUST00000028795"),
              "transcript": ("/ID/mouse/ENSMUST00000151406", "Rad51-"),
              "exon": ("/ID/exon/mouse/ENSMUSE00001280261/", "ENSMUSE00001280261"),
              "multiple": ("/ID/gene/mouse/multiple/ENSMUST00000108658,ENSMUST00000028795,ENSMUSE00001280261/",
                           "networkNodes")},
}
GENES = {"human": "network_100_genes.txt", "mouse": "network_92_mouse_genes.txt"}
NEASE = {"human": ("Standard.tsv", "Standard"), "mouse": ("rMATS.txt", "rmats")}
ISOFORM = {"human": ["ENST00000269305", "TP53", " ENST00000269305 ", "ENST00000269305.9", "NOSUCHGENE", "ABCF2"],
           "mouse": ["ENSMUST00000108658", "Trp53", " ENSMUST00000108658 ", "ENSMUST00000108658.4", "NOSUCHGENE",
                     "1810014B01Rik"]}
EXON = {"human": [("search", "ENSE00003518480"), ("search 3", "TP53"), ("search", " ENSE0000 3518480 "),
                  ("search", "ENSE00003518480.1"), ("search", "NOSUCHEXON"), ("search 3", "ABCF2")],
        "mouse": [("search", "ENSMUSE00001280261"), ("search 3", "Trp53"), ("search", " ENSMUSE0000 1280261 "),
                  ("search", "ENSMUSE00001280261.1"), ("search", "NOSUCHEXON"), ("search 3", "1810014B01Rik")]}
KINDS = ["id", "symbol", "spaces", "version", "unknown", "ambiguous"]
client = Client(raise_request_exception=False)
replies, requested = [], []


def offline(session, request, **kwargs):
    path = urlparse(request.url).path
    requested.append(path)
    reply = replies.pop(0) if replies else STATISTICS
    response = requests.Response()
    response.status_code, response.url, response.request = reply["status"], request.url, request
    response._content = reply["body"].encode()
    reply["path"] = path
    return response


requests.Session.send = offline


def nease_run(organism):
    name, kind = NEASE[organism]
    with open(f"{FILES}/{name}", "rb") as f:
        response = client.post("/nease_analysis", {"organism": organism, "inputType": kind, "splicing-events-file": f,
                                                   "analysis_name": f"baseline-{organism}"})
    return response.context["run_id"]


def network_job(organism):
    with open(f"{FILES}/{GENES[organism]}") as f:
        job = network_jobs.save_job(f.read().split(), organism)
    path = os.path.join(network_jobs.JOBS_PATH, f"{job}.json")
    with open(path) as f:
        data = json.load(f)
    data["created"] = 4e9  # never expires
    with open(path, "w") as f:
        json.dump(data, f)
    return job


def count_queries(url):
    statements = []
    listener = lambda conn, cursor, statement, *args: statements.append(statement)
    event.listen(Engine, "before_cursor_execute", listener)
    with CaptureQueriesContext(connection) as queries:
        response = client.get(url)
    event.remove(Engine, "before_cursor_execute", listener)
    assert response.status_code == 200, url
    return len(statements) + len(queries), response.content.decode()


def median_ms(url):
    times = []
    for _ in range(6):
        start = time.perf_counter()
        client.get(url)
        times.append(1000 * (time.perf_counter() - start))
    return round(statistics.median(times[1:]), 1)


def search_case(organism, form, kind, field, value):
    data = {field: value, "organism": organism}
    url = "/isoform_level" if form == "isoform" else "/exon_level"
    response = client.get(url, data)
    case = {"organism": organism, "form": form, "kind": kind, "method": "get", "url": url, "data": data,
            "status": response.status_code}
    if response.has_header("Location"):
        return case | {"location": response["Location"]}
    return case | {"message": response.context["error"]}


def classic_case(run_id, outcome, answers):
    url = "/nease_analysis/extra_functions?" + urlencode({"func": "classic", "runId": run_id, "databases": "KEGG_2021_Human"})
    replies[:] = answers
    requested.clear()
    response = client.get(url)
    assert len(requested) == len(answers), requested
    return {"outcome": outcome, "enrichr": answers, "method": "get", "url": url, "data": {},
            "status": response.status_code, "body": response.content.decode()}


def translate(execute, sql, *args):
    return execute(sql.replace(" ILIKE ", " LIKE "), *args)


recorded = {"queries": [], "pages": [], "search": [], "classic": [], "times_ms": {}}
with connection.execute_wrapper(translate):
    for organism, pages in PAGES.items():
        run_id = nease_run(organism)
        pages = pages | {"network": (f"/vis_network/job/{organism}/{network_job(organism)}", "vis.DataSet"),
                         "nease": (f"/nease_analysis?runId={run_id}", f"baseline-{organism}")}
        for page, (url, marker) in pages.items():
            count, html = count_queries(url)
            assert marker in html, (url, marker)
            recorded["queries"].append({"organism": organism, "page": page, "method": "get", "url": url, "status": 200,
                                        "count": count})
            recorded["pages"].append({"organism": organism, "page": page, "url": url, "marker": marker})
            recorded["times_ms"][f"{organism} {page}"] = median_ms(url)
        for kind, value in zip(KINDS, ISOFORM[organism], strict=True):
            recorded["search"].append(search_case(organism, "isoform", kind, "search", value))
        for kind, (field, value) in zip(KINDS, EXON[organism], strict=True):
            recorded["search"].append(search_case(organism, "exon", kind, field, value))
        if organism == "human":
            added = {"status": 200, "body": json.dumps({"userListId": 1, "shortId": "a"})}
            result = {"status": 200, "body": TERMS}
            recorded["classic"] = [
                classic_case(run_id, "success", [dict(reply) for reply in (STATISTICS, STATISTICS, added, result)]),
                classic_case(run_id, "failure", [{"status": 500, "body": "unavailable"}])]
with open(OUTPUT, "w") as f:
    json.dump(recorded, f, indent=1)
for name, value in recorded["times_ms"].items():
    print(name, value, "ms")
for case in recorded["search"]:
    print(case["organism"], case["form"], case["kind"], case.get("location") or case["message"])
for case in recorded["classic"]:
    print(case["outcome"], case["status"], [reply["path"] for reply in case["enrichr"]], case["body"][:200])
print({f"{case['organism']} {case['page']}": case["count"] for case in recorded["queries"]})
