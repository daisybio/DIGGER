import os
import subprocess
import sys

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from .Process import network_jobs

IDS = ["ENST00000269305", "ENST00000357654"]


@pytest.mark.fast
def test_production_writes_info_but_not_debug_to_the_container_log():
    code = """
import logging, django
django.setup()
logging.getLogger("domain.views").info("info probe")
logging.getLogger("domain.nease.nease").debug("debug probe")
"""
    env = os.environ | {"DJANGO_SETTINGS_MODULE": "DomainExplorer.settings.production"}
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env)
    assert result.returncode == 0, result.stderr
    assert "INFO domain.views: info probe" in result.stderr
    assert "debug probe" not in result.stderr + result.stdout


@pytest.mark.fast
def test_production_logs_the_traceback_of_an_unhandled_page_error_but_no_404():
    code = """
import django
django.setup()
from django.conf import settings
from django.test import Client
from django.urls import path

def broken(request):
    raise RuntimeError("page error probe")

urlpatterns = [path("broken", broken)]
settings.ROOT_URLCONF = "__main__"
client = Client(raise_request_exception=False, HTTP_HOST=settings.ALLOWED_HOSTS[0])
assert client.get("/broken").status_code == 500
assert client.get("/ENSG00000141510").status_code == 404
"""
    env = os.environ | {"DJANGO_SETTINGS_MODULE": "DomainExplorer.settings.production"}
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env)
    assert result.returncode == 0, result.stderr
    assert result.stderr.count("RuntimeError: page error probe") == 1
    assert "ERROR django.request: Internal Server Error: /broken" in result.stderr
    assert "ENSG00000141510" not in result.stderr


@pytest.mark.fast
@pytest.mark.django_db
def test_log_of_a_network_job_does_not_contain_the_submitted_ids(client, caplog, capfd, tmp_path, monkeypatch):
    monkeypatch.setattr(network_jobs, "JOBS_PATH", str(tmp_path))
    table = f"id\ttpm\n{IDS[0]}\t5\n{IDS[1]}\t9\n".encode()
    response = client.post("/network_analysis/", {
        "option2": "1", "organism": "human", "transcript-count-max": "2",
        "gene-count-file": SimpleUploadedFile("counts.tsv", table)}, follow=True)
    assert response.status_code == 200 and response.redirect_chain
    assert "Starting network analysis with 2 rows" in caplog.text
    output = caplog.text + "".join(capfd.readouterr())
    assert not [submitted for submitted in IDS if submitted in output]


@pytest.mark.fast
@pytest.mark.django_db
def test_failed_nease_run_logs_its_traceback(client, caplog):
    client.post("/nease_analysis", {
        "organism": "human", "inputType": "Standard",
        "splicing-events-file": SimpleUploadedFile("bad.tsv", b"bad\ninvalid\n")})
    assert "NEASE run failed" in caplog.text
    assert "Traceback (most recent call last)" in caplog.text
