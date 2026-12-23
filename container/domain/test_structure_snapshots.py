"""Pages, search forms and NEASE results of both organisms, recorded before the code was restructured.

The golden files are recorded once, with UPDATE_GOLDEN=1.
"""
import gzip
import json
import os
import re

import pandas as pd
import pytest
import requests
from django.core.files.uploadedfile import SimpleUploadedFile

from .Process import nease_output as no
from .test_snapshot_reader import read_page
from .test_nease import FILES, sorted_enrichment

GOLDEN = os.path.join(FILES, "golden")
GENES = {"human": "network_100_genes.txt", "mouse": "network_92_mouse_genes.txt"}
PAGES = {
    "human": {
        "gene": "/ID/gene/human/ENSG00000051180/",
        "transcript": "/ID/human/ENST00000269305",
        "transcript_missing_domain": "/ID/human/ENST00000413465",
        "exon": "/ID/exon/human/ENSE00003611871/",
        "exon_without_domain": "/ID/exon/human/ENSE00003605891/",
        "multiple": "/ID/gene/human/multiple/ENST00000269305,ENST00000267868,ENSE00003611871,ENST0/",
        "isoform_form": "/isoform_level",
        "exon_form": "/exon_level",
    },
    "mouse": {
        "gene": "/ID/gene/mouse/ENSMUSG00000027323/",
        "transcript": "/ID/mouse/ENSMUST00000151406",
        "transcript_missing_domain": "/ID/mouse/ENSMUST00000206147",
        "exon": "/ID/exon/mouse/ENSMUSE00001280261/",
        "exon_without_domain": "/ID/exon/mouse/ENSMUSE00001312030/",
        "multiple": "/ID/gene/mouse/multiple/ENSMUST00000108658,ENSMUST00000028795,ENSMUSE00001280261,ENSMUST0/",
        "isoform_form": "/isoform_level?search=ENSMUSX&organism=mouse",
        "exon_form": "/exon_level?search=ENSMUSX&organism=mouse",
    },
}
NEASE = {"human": ("Standard.tsv", "Standard"), "mouse": ("rMATS.txt", "rmats")}
ORGANISMS = sorted(PAGES)


@pytest.fixture(autouse=True)
def enrichr_offline(monkeypatch):
    """The NEASE result page asks Enrichr for its list of libraries."""
    def send(session, request, **kwargs):
        assert request.url.endswith("/datasetStatistics"), request.url
        response = requests.Response()
        response.status_code, response.url, response.request = 200, request.url, request
        response._content = json.dumps({"statistics": [{"libraryName": "Library_A"}, {"libraryName": "Library_B"}]}).encode()
        return response
    monkeypatch.setattr(requests.Session, "send", send)


def compare(name, actual, record=True):
    path = os.path.join(GOLDEN, f"structure_{name}.json.gz")
    if record and os.environ.get("UPDATE_GOLDEN"):
        with open(path, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0, filename="") as f:
            f.write(json.dumps(actual, indent=0).encode())
    with gzip.open(path, "rt") as f:
        expected = json.load(f)
    assert actual.keys() == expected.keys()
    for part in expected:
        assert actual[part] == expected[part], part


def page(response):
    assert response.status_code == 200
    return read_page(response.content.decode())


@pytest.mark.slow
@pytest.mark.django_db
@pytest.mark.parametrize("organism", ORGANISMS)
@pytest.mark.parametrize("name", PAGES["human"])
def test_page_matches_structure_snapshot(client, organism, name):
    actual = page(client.get(PAGES[organism][name]))
    if name in ("transcript", "transcript_missing_domain", "exon", "multiple"):
        assert any("from" in item for items in actual["graphs"].values() for item in items)
    if name == "exon":
        # Partners with the same percentage are in set order, so the preselected one differs between processes.
        assert actual.pop("selected")[0] in {partner[2] for partner in actual["partners"]}
    compare(f"{organism}_{name}", actual)


EDGE = r'\{"from": "[^"]*", "to": "([^"]*)"[^{}]*"confidence": "original"\}, '
CHANGES = {
    "changed cell": (r"<td>Retained</td>", "<td>Affected</td>"),
    "missing row": (r"<tr>(?:(?!</tr>).)*>Retained<.*?</tr>", ""),
    "missing edge": (EDGE, ""),
    "other endpoint": (EDGE, lambda edge: edge[0].replace(f'"to": "{edge[1]}"', '"to": "1"')),
    "other confidence": (EDGE, lambda edge: edge[0].replace('"original"', '"high"')),
    "other label": (r'"label": "Brca2', '"label": "Brca3'),
}


@pytest.mark.slow
@pytest.mark.django_db
@pytest.mark.parametrize("change", CHANGES)
def test_structure_snapshot_notices(client, change):
    html = client.get(PAGES["mouse"]["transcript"]).content.decode()
    changed, count = re.subn(*CHANGES[change], html, count=1, flags=re.S)
    assert count == 1
    with pytest.raises(AssertionError):
        compare("mouse_transcript", read_page(changed), record=False)


@pytest.mark.slow
@pytest.mark.django_db
@pytest.mark.parametrize("organism", ORGANISMS)
def test_network_page_matches_structure_snapshot(client, organism):
    with open(os.path.join(FILES, GENES[organism])) as f:
        response = client.post("/network_analysis/", {"option1": "1", "organism": organism, "input": f.read()})
    actual = page(client.get(response.url))
    assert actual["graphs"]
    compare(f"{organism}_network", actual)


def submit(client, organism, **fields):
    name, input_type = NEASE[organism]
    with open(os.path.join(FILES, name), "rb") as f:
        return client.post("/nease_analysis", {"organism": organism, "inputType": input_type, "splicing-events-file": f,
                                               "analysis_name": "snapshot", "predicted-checkbox-high": "on", **fields})


@pytest.mark.slow
@pytest.mark.django_db
@pytest.mark.parametrize("organism", ORGANISMS)
def test_nease_result_matches_structure_snapshot(client, organism):
    fresh = submit(client, organism)
    run_id = fresh.context["run_id"]
    pages = {
        "fresh": page(fresh),
        "reopened": page(client.get("/nease_analysis", {"runId": run_id})),
        "example": page(client.post("/nease_analysis", {"previousAnalysis": run_id, "example": "true"})),
    }
    assert all(len(table["rows"]) > 1 for table in pages["fresh"]["tables"][:2])
    compare(f"{organism}_nease", pages)

    enrichment = sorted_enrichment(no.get_nease_events(run_id)[0].enrichment)
    path = os.path.join(GOLDEN, f"structure_{organism}_enrichment.csv.gz")
    if os.environ.get("UPDATE_GOLDEN"):
        enrichment.to_csv(path, index=False, compression={"method": "gzip", "mtime": 0})
    expected = sorted_enrichment(pd.read_csv(path, keep_default_na=False))
    pd.testing.assert_frame_equal(enrichment, expected, check_dtype=False, rtol=1e-9, atol=0)


@pytest.mark.slow
@pytest.mark.django_db
@pytest.mark.parametrize("organism", ORGANISMS)
def test_new_nease_example_matches_structure_snapshot(client, organism):
    compare(f"{organism}_nease_new_example", page(submit(client, organism, example="true")))


@pytest.mark.slow
@pytest.mark.django_db
def test_unreadable_nease_input_matches_structure_snapshot(client):
    file = SimpleUploadedFile("events.mats.tsv", b"bad\ninvalid\n")
    compare("nease_error", page(client.post("/nease_analysis", {"organism": "human", "inputType": "Standard",
                                                               "splicing-events-file": file})))
