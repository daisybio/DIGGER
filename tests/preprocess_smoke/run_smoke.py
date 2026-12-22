"""Run every preprocess stage end to end on synthetic fixtures inside the digger-web image.

Usage (see run.sh): python run_smoke.py <repo> <scratch> [--strict]
The parent process prepares a scratch copy of preprocess/ and runs each stage in a child process.
"""
import os
import runpy
import shutil
import subprocess
import sys
import warnings

HERE = os.path.dirname(os.path.abspath(__file__))
STAGES = ["clean", "map", "predict", "cumulate", "extend"]


def count_lines(path):
    with open(path) as f:
        return sum(1 for _ in f)


def child(stage, strict):
    import builtins
    import json
    import socket

    import mygene

    def no_network(*a, **k):
        raise RuntimeError("network access attempted")

    socket.socket.connect = no_network
    builtins.input = no_network
    os.environ.setdefault("MPLBACKEND", "Agg")

    stub = json.load(open("mygene_stub.json"))

    def querymany(self, qlist, scopes=None, fields=None, species=None, **kw):
        with open("mygene_calls.log", "a") as log:
            log.write(f"{scopes} {len(qlist)}\n")
        return [{"query": q, "_id": "5" + str(i), "uniprot": {"Swiss-Prot": stub[q]}} if q in stub
                else {"query": q, "notfound": True} for i, q in enumerate(qlist)]

    mygene.MyGeneInfo.querymany = querymany

    warnings.simplefilter("default")
    warnings.simplefilter("ignore", ResourceWarning)
    if strict:
        for cat in (DeprecationWarning, FutureWarning, PendingDeprecationWarning):
            warnings.simplefilter("error", cat)
    sys.path.insert(0, os.getcwd())
    runpy.run_path("main_ddi_extend.py", run_name="__main__")


def expect(stage, preprocess_dir):
    p = lambda *x: os.path.join(preprocess_dir, *x)  # noqa: E731
    if stage == "clean":
        files = sorted(f for f in os.listdir(p("sourcedata")) if f.startswith("source"))
        assert len(files) == 8, files
        for f in files:
            assert count_lines(p("sourcedata", f)) > 5, f
            print(f"  {f}: {count_lines(p('sourcedata', f))} interactions")
        print("  mygene calls:", open(p("mygene_calls.log")).read().split("\n")[:-1])
    elif stage == "map":
        for f in ("pfam-seq-sp", "pfam-seq-tr"):
            n = count_lines(p("sourcedata", f))
            assert n > 10, f
            print(f"  sourcedata/{f}: {n} lines")
    elif stage == "predict":
        for f in ("result-all", "pfam-pfam-interaction-calculated", "newpvalue-all", "3did", "negative_set",
                  "pfam-pfam-interaction-goldstandard", "pfam-pfam-interaction-negative", "unionkbdock3did"):
            n = count_lines(p("resultdata", f))
            assert n >= 2, f
            print(f"  resultdata/{f}: {n} lines")
        print("  result-all header:", open(p("resultdata", "result-all")).readline().strip())
    elif stage == "cumulate":
        n = count_lines(p("resultdata", "predicted_ddi_ppi_alt.tsv"))
        assert n >= 2
        print(f"  resultdata/predicted_ddi_ppi_alt.tsv: {n} lines")
        print("  header:", open(p("resultdata", "predicted_ddi_ppi_alt.tsv")).readline().strip())
    elif stage == "extend":
        import pickle
        org = os.path.join(os.path.dirname(preprocess_dir), "container", "domain", "data", "Mus musculus[mouse]")
        for f in sorted(os.listdir(org)):
            print(f"  {f}: {os.path.getsize(os.path.join(org, f))} bytes")
        g = pickle.load(open(os.path.join(org, "DomainG.pkl"), "rb"))
        conf = {}
        for _, _, d in g.edges(data=True):
            conf[d["confidence"]] = conf.get(d["confidence"], 0) + 1
        print("  DomainG edges by confidence:", conf, "nodes:", g.number_of_nodes())
        assert conf.get("original") == 3 and len(conf) > 1, conf


def extras(preprocess_dir, work):
    """Scripts outside main_ddi_extend: create_db_mapping, digger_data_creation, missing_gene_symbols."""
    import make_fixtures

    make_fixtures.generate_db_data(os.path.join(preprocess_dir, "db_data"))
    r = subprocess.run([sys.executable, "-W", "default", "create_db_mapping.py"], cwd=preprocess_dir,
                       capture_output=True, text=True)
    print("create_db_mapping rc", r.returncode, r.stdout.strip()[-200:], r.stderr.strip()[-500:])
    assert r.returncode == 0
    import pandas as pd
    mouse = pd.read_pickle(os.path.join(preprocess_dir, "db_data", "Mouse"))
    print("  db_data/Mouse shape", mouse.shape, "dtypes:", dict(mouse.dtypes.astype(str)))
    assert len(mouse) > 0

    code = (
        "import sys, warnings, json, mygene, requests\n"
        "warnings.simplefilter('error', DeprecationWarning); warnings.simplefilter('error', FutureWarning)\n"
        "mygene.MyGeneInfo.querymany = lambda self, q, **k: [{'query': x, 'symbol': 'S' + x} for x in q]\n"
        "class R: text = json.dumps([{'_id': '1', 'symbol': 'A'}, {'query': '2', 'notfound': True}])\n"
        "requests.post = lambda url, params=None: R()\n"
        "sys.path.insert(0, 'predict_interactions'); sys.path.insert(0, 'extend_digger')\n"
        "import digger_data_creation as d, missing_gene_symbols as m\n"
        "print('symbols', m.get_gene_symbol([1, 2], ['mouse']))\n"
        "org = '../container/domain/data/Mus musculus[mouse]'\n"
        "d.extend_data(org, '.', 'sourcedata/mart_export.txt', 'resultdata/predicted_ddi_ppi_alt.tsv')\n"
        "import pickle; g = pickle.load(open('DomainG_ext.pkl', 'rb')); print('DomainG_ext', g)\n"
    )
    r = subprocess.run([sys.executable, "-c", code], cwd=preprocess_dir, capture_output=True, text=True)
    print("unused scripts rc", r.returncode, r.stdout.strip()[-400:], r.stderr.strip()[-800:])
    assert r.returncode == 0


def main():
    repo, scratch = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    strict = "--strict" in sys.argv
    shutil.rmtree(scratch, ignore_errors=True)
    work = os.path.join(scratch, "work")
    preprocess_dir = os.path.join(work, "preprocess")
    shutil.copytree(os.path.join(repo, "preprocess"), preprocess_dir)
    os.makedirs(os.path.join(scratch, "container", "domain", "nease", "data", "Mus musculus[mouse]"))
    sys.path.insert(0, HERE)
    import make_fixtures

    make_fixtures.generate(preprocess_dir, os.path.join(work, "container", "domain", "data"))
    for stage in STAGES:
        make_fixtures.write_yaml(preprocess_dir, stage)
        print(f"== stage {stage} (strict={strict})")
        r = subprocess.run([sys.executable, os.path.abspath(__file__), repo, scratch, "--child", stage]
                           + (["--strict"] if strict else []), cwd=preprocess_dir, capture_output=True, text=True)
        tail = "\n".join(r.stdout.strip().split("\n")[-3:])
        warns = sorted({l.strip() for l in r.stderr.split("\n") if "Warning" in l})
        print(f"  rc={r.returncode} stdout tail: {tail}")
        for w in warns:
            print("  WARN:", w[:220])
        if r.returncode != 0:
            print(r.stderr[-3000:])
            sys.exit(1)
        expect(stage, preprocess_dir)
    if not strict:
        print("== extras")
        extras(preprocess_dir, work)
    print("SMOKE OK")


if __name__ == "__main__":
    if "--child" in sys.argv:
        child(sys.argv[sys.argv.index("--child") + 1], "--strict" in sys.argv)
    else:
        main()
