import hashlib
import json
import os

import pandas as pd
import pytest

from .Process import nease_output as no

FILES = os.path.join(os.path.dirname(__file__), "test_files")
GOLDEN = os.path.join(FILES, "golden", "standard_human.json")
BASE = {'rm_not_in_frame': False, 'divisible_by_3': False, 'min_delta': 0.05,
        'majiq_confidence': 0.95, 'only_ddis': False, 'confidences': []}


def read_input(name):
    path = os.path.join(FILES, name)
    with open(path, "rb") as f:
        return no.read_extra_spaces(f) if no.file_needs_cleaning(f) else pd.read_table(path)


def info_tables(name, organism, db_type, p_value):
    _, tables, _ = no.run_nease(read_input(name), organism, dict(BASE, db_type=db_type, p_value=p_value),
                                "filename", "custom_name")
    return tables


def is_number(cell):
    try:
        float(cell)
    except ValueError:
        return False
    return True


def summarize(tables):
    def digest(df):
        # Cells such as "Affected binding" list partners in set-iteration order, which changes between runs.
        order_free = df.astype(str).applymap(lambda cell: cell if is_number(cell) else "".join(sorted(cell)))
        rows = order_free.sort_values(list(df.columns)).to_csv(index=False)
        return hashlib.sha256(rows.encode()).hexdigest()
    return {name: {"rows": len(df), "sha256": digest(df)} for name, df in sorted(tables.items())}


@pytest.mark.fast
@pytest.mark.django_db
def test_standard_human_matches_golden_snapshot():
    actual = summarize(info_tables("Standard.tsv", "human", "Standard", 1))
    if os.environ.get("UPDATE_GOLDEN"):
        with open(GOLDEN, "w") as f:
            json.dump(actual, f, indent=1)
    with open(GOLDEN) as f:
        assert actual == json.load(f)


@pytest.mark.slow
@pytest.mark.django_db
def test_rmats_mouse_tighter_p_value_never_adds_results():
    loose = info_tables("rMATS.txt", "mouse", "rmats", 0.05)
    tight = info_tables("rMATS.txt", "mouse", "rmats", 0.001)
    for name in ("domains", "edges", "elm", "pdb"):
        assert len(tight[name]) <= len(loose[name]), name
    assert len(loose["domains"]) > len(tight["domains"])
