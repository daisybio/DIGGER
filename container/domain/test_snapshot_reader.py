"""Reads a page into plain data for the snapshots of test_structure_snapshots.py."""
import re
from html.parser import HTMLParser

UUID = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}")
GRAPH = re.compile(
    r"""(?:const|var|let)\s+(?P<name>\w*(?:nodes|edges))\s*=\s*(?:\{|new\ vis\.DataSet\(\[)
      | "(?P<confidence>original|high|mid|low)":\s*\[
      | (?P<item>\{\s*(?:id|from)\s*:(?:[^{}"']|"[^"]*"|'[^']*'|\{[^{}]*\})*\})""", re.X | re.I)
FIELD = re.compile(r"""(\w+)\s*:\s*("[^"]*"|'[^']*'|\{[^{}]*\}|\[[^\]]*\]|[^,}]*)""")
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


class PageReader(HTMLParser):
    def __init__(self):
        super().__init__()
        self.text, self.elements, self.tables, self.graphs = [], [], [], {}
        self.partners, self.selected, self.target = [], [], None
        self.hidden, self.row, self.cell, self.links, self.script = None, None, None, [], ""

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ("script", "style"):
            self.hidden, self.script = tag, ""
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
            for key, items in graphs(self.script).items():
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
