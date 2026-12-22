import gzip
import os
import pickle
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import pandas as pd
import pytest
from django.conf import settings
from django.db import connection
from django.test.utils import CaptureQueriesContext
from sqlalchemy import event

from .nease import nease
from .Process import process_data as pr
from .Process import proteininfo, queries
from .Process.load_data import DomainG_all
from .test_page_snapshots import PAGES

LEGACY = os.path.join(os.path.dirname(__file__), "test_files", "legacy_run")


@pytest.mark.slow
def test_wsgi_shares_one_graph_and_opens_no_connection_before_the_fork():
    code = """
import DomainExplorer.wsgi, gc
from django.conf import settings
from django.db import connections
from domain.nease import load
from domain.Process.load_data import DomainG_all
assert load.network["human"] is DomainG_all["human"] and load.network["mouse"] is DomainG_all["mouse"]
assert settings.DATABASE_ENGINE.pool.checkedin() == settings.DATABASE_ENGINE.pool.checkedout() == 0
assert all(c.connection is None for c in connections.all(initialized_only=True))
assert gc.get_freeze_count() > 0
"""
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


@pytest.mark.fast
@pytest.mark.django_db
@pytest.mark.parametrize("name", PAGES)
def test_pages_need_few_queries(client, name):
    statements = []

    def record(conn, cursor, statement, *args):
        statements.append(statement)

    event.listen(settings.DATABASE_ENGINE, "before_cursor_execute", record)
    try:
        with CaptureQueriesContext(connection) as queries:
            assert client.get(PAGES[name]).status_code == 200
    finally:
        event.remove(settings.DATABASE_ENGINE, "before_cursor_execute", record)
    assert statements and len(queries) + len(statements) <= 30


@pytest.mark.fast
def test_batched_lookup_matches_single_lookups_and_skips_unknown_ids():
    known = ["ENST00000269305", "ENST00000357654"]
    batch = pr.tranIDs_convert(known + ["ENST0"], "human")
    assert batch == {transcript: pr.tranID_convert(transcript, "human") for transcript in known}
    assert batch["ENST00000269305"][1:4] == ("TP53", "ENSG00000141510", "7157")
    assert pr.tranID_convert("ENST0", "human") == 0


@pytest.mark.fast
def test_transcript_without_ncbi_gene_id_does_not_break_the_batch():
    query = 'SELECT "Transcript stable ID" FROM gene_info_human WHERE "NCBI gene ID" IS NULL LIMIT 1'
    without_id = pd.read_sql_query(query, queries.engine).iloc[0, 0]
    batch = pr.tranIDs_convert([without_id, "ENST00000269305"], "human")
    assert batch[without_id][3] is False and batch["ENST00000269305"][3] == "7157"


@pytest.mark.slow
def test_run_saved_without_graph_gets_the_same_graph_back(tmp_path):
    with gzip.open(os.path.join(LEGACY, "standard_human.pkl.gz")) as f:
        run = pickle.load(f)
    saved_graph, run.Join = run.Join, None
    shared_edges = DomainG_all["human"].number_of_edges()
    path = tmp_path / "run.pkl"
    path.write_bytes(pickle.dumps(run))

    loaded = nease.load(str(path))

    assert loaded.Join is not DomainG_all["human"]
    assert loaded.Join.adj == saved_graph.adj
    assert DomainG_all["human"].number_of_edges() == shared_edges > saved_graph.number_of_edges()


@pytest.mark.slow
def test_protein_images_can_be_drawn_in_parallel():
    """Gunicorn runs two threads per worker, so one drawing must not clear the figure of the other."""
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda ID: proteininfo.get_protein_info(ID, "human"),
                                ["ENST00000269305", "ENST00000357654"] * 8))
    assert all(results)
