import pandas as pd
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.template.loader import render_to_string
from django.utils.html import escape

from .Process import nease_output as no
from .nease.process import webify_table

PROBE = "<svg onload=alert(1)>"


def assert_escaped(html):
    assert PROBE not in html
    assert escape(PROBE) in html


@pytest.mark.fast
@pytest.mark.django_db
@pytest.mark.parametrize("path", [
    f"/ID/exon/human/{PROBE}/",
    f"/nease_analysis/extra_functions?runId=1&func={PROBE}",
])
def test_url_values_are_escaped(client, path):
    assert_escaped(client.get(path).content.decode())


@pytest.mark.fast
@pytest.mark.parametrize("template,name", [
    ("setup/exon_level.html", "error"),
    ("setup/isoform_level.html", "error"),
    ("setup/nease_setup.html", "error_msg"),
    ("setup/network.html", "error_message"),
    ("visualization/no_info.html", "name"),
])
def test_messages_are_escaped(template, name):
    assert_escaped(render_to_string(template, {name: PROBE}))


@pytest.mark.fast
@pytest.mark.parametrize("template", ["nease_result", "nease_result_example"])
def test_nease_names_are_escaped_in_html_and_script(template):
    name = PROBE + '";alert(2);//'
    html = render_to_string(f"visualization/{template}.html",
                            {"custom_name": name, "input_name": name, "time_left": 7})
    assert_escaped(html)
    assert '";alert(2)' not in html


@pytest.mark.fast
def test_uploaded_file_name_in_network_error_is_escaped(client):
    response = client.post("/network_analysis/", {
        "option2": "1", "organism": "human", "gene-count-file": SimpleUploadedFile(PROBE, b"a\n")})
    assert_escaped(response.content.decode())


@pytest.mark.fast
def test_linked_table_cells_are_escaped():
    table = pd.DataFrame({"Gene name": [f"A,{PROBE}"], "NCBI gene ID": ["1, 2"], "Exon stable ID": [PROBE]})
    linked = webify_table(table, {"link_col": ["Gene name", "Exon stable ID"], "link_prefix": ["g/", "e/"],
                                  "link_id": ["NCBI gene ID", None], "drop_col": ["NCBI gene ID"]})
    for cell in linked.iloc[0]:
        assert_escaped(cell)
    assert '<a href="g/1" target="_blank">A</a>' in linked["Gene name"][0]


@pytest.mark.fast
def test_standard_format_error_has_no_markup():
    with pytest.raises(ValueError, match="Could not recognize the standard format") as error:
        no.nease.run(pd.DataFrame({"a": [1], "b": [2], "c": [3]}))
    assert "<" not in str(error.value)
