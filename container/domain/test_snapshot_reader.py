"""Reads a page into plain data for the snapshots of test_structure_snapshots.py."""
import json
import re
from html.parser import HTMLParser

import pytest
from django.utils.html import json_script

UUID = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}")
GRAPH = re.compile(
    r"""(?:const|var|let)\s+(?P<name>\w*(?:nodes|edges))\s*=\s*(?:\{|new\ vis\.DataSet\(\[)
      | "(?P<confidence>original|high|mid|low)":\s*\[
      | (?P<item>\{\s*(?:id|from)\s*:(?:[^{}"']|"[^"]*"|'[^']*'|\{[^{}]*\})*\})""", re.X | re.I)
FIELD = re.compile(r"""(\w+)\s*:\s*("[^"]*"|'[^']*'|\{[^{}]*\}|\[[^\]]*\]|[^,}]*)""")
CONFIDENCES = ("", "original", "high", "mid", "low")
ATTRIBUTES = ("id", "name", "type", "value", "href", "src", "onclick", "for", "action", "checked", "disabled", "selected")


def squeeze(text):
    return UUID.sub("<uuid>", " ".join(text.split()))


def cell_value(text):
    """Partner lists and the direction of a domain pair follow set order, which changes between processes."""
    pairs = re.sub(r"(PF\d+)-(PF\d+)", lambda pair: "-".join(sorted(pair.groups())), squeeze(text))
    return ", ".join(sorted(pairs.split(", ")))


def graph_item(source):
    item = {key: value.strip().strip("\"'").strip() for key, value in FIELD.findall(source.strip()[1:-1])}
    if "from" in item:
        # The graphs are undirected and networkx returns the two ends in set order.
        item["from"], item["to"] = sorted((item["from"], item["to"]))
        if "title" in item:
            item["title"] = " ".join(sorted(item["title"].split()))
    return item


def graphs(script):
    found, name, confidence = {}, None, ""
    for match in GRAPH.finditer(script):
        if match["name"]:
            name, confidence = match["name"], ""
        elif match["confidence"]:
            confidence = match["confidence"]
        elif name:
            found.setdefault(f"{name} {confidence}".strip(), []).append(graph_item(match["item"]))
    return {key: sorted(items, key=lambda item: sorted(item.items())) for key, items in found.items()}


def script_value(key, value):
    if key == "width":
        return "WIDTH_SCALE" if value == 1 else f"WIDTH_SCALE * {value}"
    if isinstance(value, dict):
        return "{" + ", ".join(f"{name}: '{item}'" for name, item in value.items()) + "}"
    return json.dumps(value, ensure_ascii=False)


def json_graph(script):
    """The nodes or edges of a JSON script by confidence, written like the JavaScript objects of the recorded pages."""
    found = {}
    data = json.loads(script)
    for item in data if isinstance(data, list) else []:
        if isinstance(item, dict) and ("id" in item or "from" in item):
            fields = [f"{key}: {script_value(key, value)}" for key, value in item.items() if key != "confidence"]
            found.setdefault(item.get("confidence", ""), []).append("{" + ", ".join(fields) + "},")
    return dict(sorted(found.items(), key=lambda group: CONFIDENCES.index(group[0])))


def graphs_of_json(name, script):
    return {f"{name} {confidence}".strip(): sorted((graph_item(item.rstrip(",")) for item in items),
                                                   key=lambda item: sorted(item.items()))
            for confidence, items in json_graph(script).items()}


class PageReader(HTMLParser):
    def __init__(self):
        super().__init__()
        self.text, self.elements, self.tables, self.graphs = [], [], [], {}
        self.partners, self.selected, self.target = [], [], None
        self.hidden, self.row, self.cell, self.links, self.script = None, None, None, [], ""
        self.json_id = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ("script", "style"):
            self.hidden, self.script = tag, ""
            self.json_id = attrs.get("id", "") if attrs.get("type") == "application/json" else None
        elif tag in ("table", "tr", "td", "th"):
            self.start_table_part(tag, attrs)
        elif self.cell is not None:
            self.links += [attrs[key] for key in ("href", "onclick", "src") if attrs.get(key)]
        elif not self.start_partner(tag, attrs) and tag != "link":
            self.add_element(tag, attrs)

    def start_table_part(self, tag, attrs):
        if tag == "table":
            self.tables.append({"id": attrs.get("id") or "", "rows": []})
        elif tag == "tr":
            self.row = []
        elif self.row is not None:
            self.cell, self.links = "", []

    def start_partner(self, tag, attrs):
        """The partners of the InteractionView are listed in set order, so they are kept apart from the text."""
        if attrs.get("name") == "InteractionChecks":
            self.partners.append([self.text[-1], attrs["value"]])
        elif tag == "label" and self.partners and attrs["for"].removesuffix("Radio") == self.partners[-1][1]:
            self.target = self.partners[-1]
        elif attrs.get("id") == "selectedInteractionView":
            self.target = self.selected
        else:
            return False
        return True

    def add_element(self, tag, attrs):
        if attrs.get("name") == "csrfmiddlewaretoken":
            attrs["value"] = "<csrf>"
        kept = [f"{key}={squeeze(attrs[key] or '')}" for key in ATTRIBUTES if key in attrs]
        if kept:
            self.elements.append(" ".join([tag, *kept]))

    def handle_endtag(self, tag):
        self.target = None
        if tag == self.hidden:
            found = graphs(self.script) if self.json_id is None else graphs_of_json(self.json_id, self.script)
            for key, items in found.items():
                self.graphs[f"{len(self.graphs)} {key}"] = items
            self.hidden = None
        elif tag in ("td", "th") and self.cell is not None:
            links = sorted(squeeze(link) for link in self.links)
            self.row.append(" | ".join([cell_value(self.cell), *links]))
            self.cell = None
        elif tag == "tr" and self.row is not None:
            if self.tables:
                self.tables[-1]["rows"].append(self.row)
            self.row = None

    def handle_data(self, data):
        if self.hidden:
            self.script += data
        elif self.cell is not None:
            self.cell += data
        elif self.target is not None:
            self.target.append(squeeze(data))
        elif data.strip():
            self.text.append(squeeze(data))


def read_page(html):
    page = PageReader()
    page.feed(html)
    for table in page.tables:
        # Sorting by percentage leaves rows with equal values in set order.
        header, rows = table["rows"][:1], table["rows"][1:]
        if header and header[0][:2] == ["Protein 1 name", "Protein 2 name"]:
            rows = [sorted(row[:2]) + row[2:] for row in rows]
        table["rows"] = header + sorted(rows)
    return {"text": page.text, "elements": page.elements, "tables": page.tables, "graphs": page.graphs,
            "partners": sorted(page.partners), "selected": page.selected}


OLD_FORM = """<script>
    const viewNodes = {"original": [ {id: "1", label: "A", color: missing, physics: true, value: "4"}, ],
                       "high": [ {id: "2", label: "B", color: missing, physics: true, value: "4"}, ], "mid": [ ], };
    const viewEdges = {"original": [ ], "high": [ {from: "2", to: "1", dashes: [2, 2, 10, 10] , length: L1, width: WIDTH_SCALE * 4}, ], };
    var edges = new vis.DataSet([ {from: '1', to: '2', title:'PPI',  color: CHOOSEN, smooth: {type: 'continuous'}}, ]);
</script>"""
NODES = [{"id": "2", "label": "B", "color": "missing", "physics": True, "value": "4", "confidence": "high"},
         {"id": "1", "label": "A", "color": "missing", "physics": True, "value": "4", "confidence": "original"}]
EDGES = [{"from": "1", "to": "2", "dashes": [2, 2, 10, 10], "length": "L1", "width": 4, "confidence": "high"}]
PPI_EDGES = [{"from": "1", "to": "2", "title": "PPI", "color": "CHOOSEN", "smooth": {"type": "continuous"}}]


def json_form(nodes=NODES, edges=EDGES):
    return json_script(nodes, "viewNodes") + json_script(edges, "viewEdges") + json_script(PPI_EDGES, "edges")


@pytest.mark.fast
def test_reader_accepts_both_forms():
    expected = read_page(OLD_FORM)["graphs"]
    assert list(expected) == ["0 viewNodes original", "1 viewNodes high", "2 viewEdges high", "3 edges"]
    actual = read_page(json_form())["graphs"]
    assert actual == expected and list(actual) == list(expected)


@pytest.mark.fast
@pytest.mark.parametrize("changed", [
    {"nodes": NODES[1:]},
    {"edges": []},
    {"nodes": [NODES[0] | {"label": "C"}, NODES[1]]},
    {"edges": [EDGES[0] | {"to": "3"}]},
    {"edges": [EDGES[0] | {"confidence": "low"}]},
], ids=["missing node", "missing edge", "other label", "other endpoint", "other confidence"])
def test_reader_notices_changes_in_json(changed):
    assert read_page(json_form(**changed))["graphs"] != read_page(OLD_FORM)["graphs"]


@pytest.mark.fast
def test_reader_keeps_tables_and_partners_apart():
    page = read_page("""<p>Genes</p><img src="a.png">
        <input name="InteractionChecks" value="1"><label for="1">TP53</label><label for="1Radio">50%</label>
        <table id="t"><tr><th>Name</th></tr><tr><td><a href="/x">PF2-PF1</a></td></tr></table>""")
    assert page["text"] == ["Genes"] and page["elements"] == ["img src=a.png"]
    assert page["partners"] == [["Genes", "1", "TP53", "50%"]]
    assert page["tables"] == [{"id": "t", "rows": [["Name"], ["PF1-PF2 | /x"]]}]
