"""NEASE runs share cached graphs, are saved without them, and do not influence each other."""
import gzip
import itertools
import os
import pickle
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pandas as pd
import pytest
from pandas.testing import assert_frame_equal

from .nease import functions, nease
from .Process import nease_output as no
from .Process.load_data import DomainG_all
from .test_nease import FILES, read_input

LEGACY = os.path.join(FILES, "legacy_run")
INPUTS = {"human": ("Standard.tsv", "Standard"), "mouse": ("rMATS.txt", "rmats")}
PREDICTED = ("high", "mid", "low")
SETTINGS = list(itertools.product(INPUTS, ((), PREDICTED), (False, True)))


def start(organism, predicted, only_ddis):
    name, input_type = INPUTS[organism]
    return nease.run(read_input(name), organism, input_type, p_value_cutoff=0.05, remove_non_in_frame=False,
                     min_delta=0.05, only_DDIs=only_ddis, confidences=list(predicted))


def tables(run):
    genes = run.enrichment.columns[3]
    pathway = run.enrichment.loc[run.enrichment[genes] != "", "Pathway ID"].iloc[0]
    edges = run.get_edges()
    # get_edges() lists the partners in set order, which differs between processes.
    for column in ("Affected binding", "Affected binding (NCBI)"):
        edges[column] = edges[column].map(lambda partners: sorted(partners.split(", ")))
    return {"enrichment": run.enrichment, "edges": edges, "pathway": run.path_analysis(pathway)}


def assert_same(actual, expected):
    for name in expected:
        assert_frame_equal(actual[name], expected[name])


def shared_graph_content():
    """Per organism: the number of nodes and a hash of all edges with their confidence."""
    return {organism: (graph.number_of_nodes(), hash(frozenset(
                (frozenset((u, v)), confidence) for u, v, confidence in graph.edges(data="confidence"))))
            for organism, graph in DomainG_all.items()}


@pytest.fixture(scope="module")
def isolated(tmp_path_factory):
    """Per setting: the tables of a run on its own, made before it was saved, and the saved file."""
    folder = tmp_path_factory.mktemp("runs")
    results = {}
    for number, setting in enumerate(SETTINGS):
        run = start(*setting)
        results[setting] = tables(run), folder / f"{number}.pkl"
        run.save(str(folder / str(number)))
    return results


@pytest.mark.slow
def test_saved_run_contains_no_graph(isolated):
    for setting, (_, path) in isolated.items():
        saved = pickle.loads(path.read_bytes())
        assert saved.Join is None and saved.ppi is None, setting
        assert path.stat().st_size < 4_000_000, setting


@pytest.mark.slow
def test_saved_run_gives_the_same_tables_in_a_fresh_process(isolated, tmp_path):
    code = """
import pickle, sys
import django
django.setup()
from domain.nease import nease
from domain.test_nease_runs import tables
with open(sys.argv[1], "wb") as f:
    pickle.dump([tables(nease.load(path)) for path in sys.argv[2:]], f)
"""
    output = tmp_path / "tables.pkl"
    paths = [str(path) for _, path in isolated.values()]
    result = subprocess.run([sys.executable, "-c", code, str(output), *paths], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    for actual, (expected, _) in zip(pickle.loads(output.read_bytes()), isolated.values(), strict=True):
        assert_same(actual, expected)


@pytest.mark.slow
def test_overlapping_runs_match_isolated_runs_after_eviction(isolated):
    shared = shared_graph_content()
    nease.join_graph.cache_clear()
    with ThreadPoolExecutor(2) as pool:
        for setting, actual in zip(SETTINGS, pool.map(lambda setting: tables(start(*setting)), SETTINGS)):
            assert_same(actual, isolated[setting][0])
    for confidence in PREDICTED:
        nease.join_graph("human", frozenset(["original", confidence]))
    assert nease.join_graph.cache_info().currsize == nease.join_graph.cache_info().maxsize == 4
    misses = nease.join_graph.cache_info().misses
    evicted = SETTINGS[0]
    assert_same(tables(start(*evicted)), isolated[evicted][0])
    assert nease.join_graph.cache_info().misses == misses + 1
    assert shared_graph_content() == shared


@pytest.mark.slow
@pytest.mark.parametrize("organism", INPUTS)
def test_eviction_while_two_runs_are_active_changes_nothing(isolated, monkeypatch, organism):
    both_running = Barrier(2, timeout=120)
    structural_degrees = functions.structural_degrees

    def evict_while_both_run(*args):
        both_running.wait()
        nease.join_graph.cache_clear()
        return structural_degrees(*args)

    monkeypatch.setattr(functions, "structural_degrees", evict_while_both_run)
    settings = [setting for setting in SETTINGS if setting[0] == organism]
    with ThreadPoolExecutor(2) as pool:
        for pair in (settings[0], settings[3]), (settings[1], settings[2]):
            for setting, actual in zip(pair, pool.map(lambda setting: tables(start(*setting)), pair)):
                assert_same(actual, isolated[setting][0])


@pytest.mark.fast
def test_run_saved_by_the_old_code_gives_the_same_pathway_table(tmp_path):
    path = tmp_path / "run.pkl"
    with gzip.open(os.path.join(LEGACY, "standard_human.pkl.gz")) as f:
        path.write_bytes(f.read())
    expected = pd.read_csv(os.path.join(LEGACY, "pathway.csv"), dtype={"NCBI gene ID": str})
    actual = nease.load(str(path)).path_analysis("path:hsa04721")
    assert_frame_equal(actual, expected, check_dtype=False, rtol=1e-9, atol=0)


@pytest.mark.fast
def test_runs_with_the_same_settings_share_one_graph():
    first = nease.join_graph("human", frozenset(["original", "high"]))
    assert nease.join_graph("human", frozenset(["high", "original"])) is first
    assert nease.join_graph("human", frozenset(["original"])) is not first
    assert first is not DomainG_all["human"]


@pytest.mark.slow
def test_plots_drawn_in_parallel_equal_plots_drawn_alone(tmp_path):
    def draw(job):
        number, folder = job
        path = str(tmp_path / f"{folder}{number}")
        if number % 2:
            no.create_plot([f"term {i}" for i in range(number)], list(range(number)), 1.3, path)
        else:
            nease.stats_domains(0.1 * number, 10, number, 1, 1, path)
        with open(path + "_thumb.jpg", "rb") as f:
            return f.read()

    alone = [draw((number, "alone")) for number in range(1, 7)]
    with ThreadPoolExecutor(2) as pool:
        together = list(pool.map(draw, [(number, "together") for number in range(1, 7)]))
    assert together == alone
