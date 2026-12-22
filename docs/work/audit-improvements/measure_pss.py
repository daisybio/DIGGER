"""Sum the memory of gunicorn (master and workers) after every worker has served the page set and one NEASE run.

Before that, every worker fills three of the four places in its graph cache with the largest human graphs; the NEASE
run fills the fourth.

Run inside the digger-verify image, from container/ (see EVIDENCE.md for the full command):
    python - WORKERS < docs/work/audit-improvements/measure_pss.py
"""
import http.client
import os
import re
import subprocess
import sys
import time

WORKERS = int(sys.argv[1])
PAGES = ["/ID/gene/human/ENSG00000141510/", "/ID/human/ENST00000269305", "/ID/human/ENST00000357654",
         "/ID/exon/human/ENSE00003518480/"]
HOOKS = "/tmp/pss_conf.py"
with open(HOOKS, "w") as f:
    # The worker PID is returned with every response, so that the script knows which worker answered.
    f.write("import os\n"
            "def post_fork(server, worker):\n"
            "    app = worker.app\n"
            "    wsgi = app.wsgi\n"
            "    def load():\n"
            "        inner = wsgi()\n"
            "        def tagged(environ, start):\n"
            "            return inner(environ, lambda s, h, *e: start(s, h + [('X-Pid', str(os.getpid()))], *e))\n"
            "        return tagged\n"
            "    app.wsgi = load\n"
            "def post_worker_init(worker):\n"
            "    from domain.nease import nease\n"
            "    for predicted in (['high', 'mid', 'low'], ['mid', 'low'], ['high', 'low']):\n"
            "        graph = nease.join_graph('human', frozenset(['original', *predicted]))\n"
            "        for only_ddis in (False, True):\n"
            "            nease.structural_degrees(graph, 'human', only_ddis)\n"
            "    assert nease.join_graph.cache_info().currsize == 3\n")


def request(method, path, body=None, headers=None):
    connection = http.client.HTTPConnection("127.0.0.1", 8000, timeout=600)
    connection.request(method, path, body, headers or {})
    response = connection.getresponse()
    data = response.read()
    return response.status, response.getheader("X-Pid"), data


def pss_mb(pid):
    with open(f"/proc/{pid}/smaps_rollup") as f:
        return int(re.search(r"^Pss:\s+(\d+)", f.read(), re.M).group(1)) / 1024


def nease_request():
    with open("domain/test_files/Standard.tsv", "rb") as f:
        table = f.read()
    fields = {"organism": "human", "inputType": "Standard", "analysis_name": "memory", "predicted-checkbox-low": "on"}
    body = b"".join(f'--x\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in fields.items())
    body += (b'--x\r\nContent-Disposition: form-data; name="splicing-events-file"; filename="Standard.tsv"\r\n\r\n'
             + table + b"\r\n--x--\r\n")
    status, _, page = request("GET", "/nease_analysis")
    token = re.search(rb'csrfmiddlewaretoken" value="(\w+)"', page).group(1).decode()
    return body, {"Content-Type": "multipart/form-data; boundary=x", "X-CSRFToken": token, "Cookie": f"csrftoken={token}"}


server = subprocess.Popen(["gunicorn", "DomainExplorer.wsgi:application", "--bind", "127.0.0.1:8000", "--preload",
                           "--timeout", "600", f"--workers={WORKERS}", "--threads=2", "-c", HOOKS],
                          stdout=open("/tmp/gunicorn.log", "w"), stderr=subprocess.STDOUT)
try:
    for _ in range(120):
        try:
            request("GET", "/about/")
            break
        except OSError:
            time.sleep(1)
    for _ in range(50):
        # With shared data the first worker answers before the others have been forked.
        children = open(f"/proc/{server.pid}/task/{server.pid}/children").read().split()
        if len(children) == WORKERS:
            break
        time.sleep(0.2)
    assert len(children) == WORKERS, children
    done = {pid: set() for pid in children}
    body, headers = nease_request()
    jobs = [("GET", path, None, None) for path in PAGES] + [("POST", "/nease_analysis", body, headers)]
    for name, (method, path, data, head) in enumerate(jobs):
        for _ in range(200):
            waiting = [pid for pid in children if name not in done[pid]]
            if not waiting:
                break
            # Pausing the finished workers makes the kernel hand the request to a waiting one.
            for pid in set(children) - set(waiting[:1]):
                os.kill(int(pid), 19)
            status, pid, page = request(method, path, data, head)
            for other in children:
                os.kill(int(other), 18)
            assert status == 200 and (method == "GET" or b"nease/" in page), (status, path, page[:300])
            done[pid].add(name)
    assert all(len(served) == len(jobs) for served in done.values()), done
    master = pss_mb(server.pid)
    workers = {pid: pss_mb(pid) for pid in children}
    print(f"master {master:.0f} MB, workers {[round(v) for v in workers.values()]} MB, "
          f"sum {master + sum(workers.values()):.0f} MB, served {done}")
except Exception:
    print(open("/tmp/gunicorn.log").read()[-1500:])
    raise
finally:
    server.terminate()
    server.wait()
