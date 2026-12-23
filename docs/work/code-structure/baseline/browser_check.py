"""Draw the graph pages in headless Chromium and record or compare what vis-network shows.

    baseline.sh old python /baseline/browser_check.py record
    baseline.sh new python /baseline/browser_check.py compare
A state is the page after one more click or selection. It holds the nodes and edges of every network on the page.
"states" follows the format of test_A16, which can only click visible, enabled elements. "combinations" holds every entry of the
drop-down lists with every confidence switch, and the first partners of the InteractionView.
"""
import gzip
import json
import os
import subprocess
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from playwright.sync_api import sync_playwright

BASELINE = "/baseline/baseline.json"
BROWSER = "/baseline/browser.json.gz"
SERVER = "http://127.0.0.1:8000"
READ = """function() {
    return this.filter(n => n.canvas?.frame?.isConnected).map(n => ({
        id: n.body.container.id,
        nodes: n.body.nodeIndices.map(id => [id, n.body.nodes[id].options.label]).sort(),
        edges: n.body.edgeIndices.map(id => {
            const e = n.body.data.edges.get(id);
            return [e.from, e.to, e.confidence];
        }).sort()
    }));
}"""
FRAMES = "new Promise(done => requestAnimationFrame(() => requestAnimationFrame(() => done(true))))"
CONTROLS = """() => [...document.querySelectorAll('.tab-pane')].map(pane => ({
    tab: pane.getAttribute('aria-labelledby'),
    boxes: [...pane.querySelectorAll('input[class*=predicted-checkbox]')].map(box => box.id),
    partners: [...pane.querySelectorAll('input[name=InteractionChecks]')].map(box => box.id).sort(),
    lists: [...pane.querySelectorAll('select[id^=nodeFilterSelect]')].map(list => [list.id, [...list.options].map(o => o.value)]),
})).filter(pane => pane.boxes.length || pane.lists.length || pane.partners.length)"""


class Page:
    def __init__(self, browser, url):
        self.errors = []
        self.page = browser.new_page()
        self.page.set_default_timeout(10000)
        self.page.on("pageerror", lambda error: self.errors.append(str(error)))
        self.page.on("console", lambda message: self.errors.append(message.text) if message.type == "error" else None)
        assert self.page.goto(SERVER + url).ok, url
        self.page.wait_for_function("Boolean(window.vis && vis.Network)")
        self.session = self.page.context.new_cdp_session(self.page)
        self.prototype = self.session.send("Runtime.evaluate", {"expression": "vis.Network.prototype"})["result"]["objectId"]

    def state(self, **action):
        self.page.evaluate(FRAMES)
        found = self.session.send("Runtime.queryObjects", {"prototypeObjectId": self.prototype})["objects"]["objectId"]
        graphs = self.session.send("Runtime.callFunctionOn", {"objectId": found, "functionDeclaration": READ,
                                                              "returnByValue": True})["result"]["value"]
        graphs.sort(key=lambda graph: graph["id"])  # Chromium returns the networks of a page in any order.
        return action | {"graphs": graphs, "errors": sorted(set(self.errors))}

    def click(self, selector):
        self.page.locator(selector).click()
        return self.state(click=selector)

    def change(self, selector, value=None):
        self.page.eval_on_selector(selector, """(element, value) => {
            if (value === null) { element.click(); return; }
            element.value = value;
            element.dispatchEvent(new Event('change', {bubbles: true}));
        }""", value)
        return self.state(change=[selector, value])


def record_page(browser, url):
    page = Page(browser, url)
    states, combinations = [page.state()], []
    for pane in page.page.evaluate(CONTROLS):
        if pane["tab"] and page.page.locator(f"#{pane['tab']}").count():
            states.append(page.click(f"#{pane['tab']}"))
            page.page.wait_for_timeout(400)  # Bootstrap fades the tab in.
        labels = [f"label[for='{box}']" for box in pane["boxes"]]
        states += [page.click(label) for label in labels
                   if page.page.locator(label).is_visible() and page.page.locator(label).is_enabled()]
    page.page.close()
    page = Page(browser, url)
    for pane in page.page.evaluate(CONTROLS):
        boxes = [f"[id='{box}']" for box in pane["boxes"]]
        for name, values in pane["lists"]:
            for value in values:
                combinations.append(page.change(f"[id='{name}']", value))
                combinations += [page.change(box) for box in boxes]
                for box in boxes:
                    page.change(box)
        for partner in pane["partners"][:2]:
            combinations.append(page.change(f"[id='{partner}']"))
    page.page.close()
    return {"states": states, "combinations": combinations}


def pages():
    with open(BASELINE) as f:
        recorded = json.load(f)["pages"]
    return [{key: case[key] for key in ("organism", "page", "url")} for case in recorded if case["page"] != "gene"]


def record_organism(organism):
    result = []
    with sync_playwright() as driver:
        browser = driver.chromium.launch()
        for case in pages():
            if case["organism"] == organism:
                result.append(case | record_page(browser, case["url"]))
                states = result[-1]["states"] + result[-1]["combinations"]
                print(organism, case["page"], len(states), "states,",
                      len({json.dumps(state["graphs"]) for state in states}), "different, first:",
                      [(len(graph["nodes"]), len(graph["edges"])) for graph in states[0]["graphs"]],
                      [error[:70] for error in states[-1]["errors"]], flush=True)
        browser.close()
    return result


def main(mode):
    server = subprocess.Popen([sys.executable, "manage.py", "runserver", "127.0.0.1:8000", "--noreload"],
                              stdout=open("/tmp/server.log", "w"), stderr=subprocess.STDOUT)
    try:
        for _ in range(120):
            try:
                urllib.request.urlopen(SERVER + "/about/").close()
                break
            except OSError:
                time.sleep(0.5)
        with ThreadPoolExecutor(2) as pool:
            result = sum(pool.map(record_organism, ("human", "mouse")), [])
    finally:
        server.terminate()
    if mode == "record":
        with gzip.open(BROWSER, "wt") as f:
            json.dump(result, f)
        with open(BASELINE) as f:
            baseline = json.load(f)
        baseline["browser"] = [{key: value for key, value in case.items() if key != "combinations"} for case in result]
        for case in baseline["browser"]:
            for state in case["states"]:
                state["graphs"] = [{"nodes": graph["nodes"], "edges": graph["edges"]} for graph in state["graphs"]]
        with open(BASELINE, "w") as f:
            json.dump(baseline, f, separators=(",", ":"))
        return 0
    with gzip.open(BROWSER, "rt") as f:
        expected = json.load(f)
    different = [f"{old['organism']} {old['page']}" for old, new in zip(expected, result, strict=True) if old != new]
    print("different:", different or "none")
    return bool(different)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
