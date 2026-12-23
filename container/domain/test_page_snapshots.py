"""Page content recorded before the audit improvements. Re-record on purpose with UPDATE_GOLDEN=1."""
import gzip
import json
import os
import re
from collections import Counter
from html.parser import HTMLParser

import pytest

from .test_snapshot_reader import json_graph

FILES = os.path.join(os.path.dirname(__file__), "test_files")
GOLDEN = os.path.join(FILES, "golden", "pages.json.gz")
GENES = os.path.join(FILES, "network_100_genes.txt")

PAGES = {
    "gene": "/ID/gene/human/ENSG00000141510/",
    "transcript_tp53": "/ID/human/ENST00000269305",
    "transcript_brca1": "/ID/human/ENST00000357654",
    "exon": "/ID/exon/human/ENSE00003518480/",
}


def order_free(text):
    """Partner lists and edge directions follow set order, which changes between processes."""
    return " ".join(sorted(re.split(r"[\s,\-\"']+", text.strip())))


class PageContent(HTMLParser):
    def __init__(self):
        super().__init__()
        self.text, self.rows, self.links, self.graph = [], [], [], []
        self.confidence = []
        self.row, self.hidden, self.json = None, None, None

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.hidden = tag
            self.json = "" if dict(attrs).get("type") == "application/json" else None
        elif tag == "tr":
            self.row = []
        elif tag == "a" and "/jobs/" not in (dict(attrs).get("href") or ""):
            self.links.append(dict(attrs).get("href") or "")

    def handle_endtag(self, tag):
        if tag == self.hidden:
            for confidence, items in json_graph(self.json).items() if self.json is not None else ():
                self.graph += map(order_free, items)
                self.confidence += [f"{confidence} {order_free(item)}" for item in items]
            self.hidden, self.json = None, None
        elif tag == "tr" and self.row is not None:
            self.rows.append(order_free(" ".join(self.row)))
            self.row = None

    def handle_data(self, data):
        if self.json is not None:
            self.json += data
        elif self.hidden == "script":
            self.graph += [order_free(item) for item in re.findall(r"\{(?:id|from): .*?\},", data)]
        elif not self.hidden and data.strip():
            (self.text if self.row is None else self.row).append(order_free(data) if self.row is None else data)


def content(html):
    page = PageContent()
    page.feed(html)
    return {name: dict(sorted(Counter(getattr(page, name)).items()))
            for name in ("text", "rows", "links", "graph", "confidence")}


def network_page(client):
    with open(GENES) as f:
        response = client.post("/network_analysis/", {"option1": "1", "organism": "human", "input": f.read()})
    assert response.status_code == 302
    return response.url


@pytest.mark.slow
@pytest.mark.django_db
@pytest.mark.parametrize("name", [*PAGES, "network"])
def test_page_content_matches_snapshot(client, name):
    response = client.get(PAGES.get(name) or network_page(client))
    assert response.status_code == 200
    actual = content(response.content.decode())
    assert actual["rows"] and actual["graph" if name != "gene" else "links"]
    golden = {}
    if os.path.exists(GOLDEN):
        with gzip.open(GOLDEN, "rt") as f:
            golden = json.load(f)
    if os.environ.get("UPDATE_GOLDEN"):
        golden[name] = actual
        with gzip.open(GOLDEN, "wt") as f:
            json.dump(golden, f)
    for part, items in golden[name].items():
        missing = Counter(items) - Counter(actual[part])
        added = Counter(actual[part]) - Counter(items)
        assert not missing and not added, (part, list(missing)[:3], list(added)[:3])
