import json
import re
import uuid

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from .Process import network_jobs

DAY = 24 * 60 * 60


@pytest.fixture(autouse=True)
def jobs_path(tmp_path, monkeypatch):
    monkeypatch.setattr(network_jobs, "JOBS_PATH", str(tmp_path))
    return tmp_path


def age(path, days):
    data = json.loads(path.read_text())
    data["created"] -= days * DAY
    path.write_text(json.dumps(data))


@pytest.mark.fast
def test_job_round_trip_and_expiry(jobs_path):
    job = network_jobs.save_job(["ENSG1", "ENSG2"], "human")
    path = jobs_path / f"{job}.json"
    assert network_jobs.load_job(job, "human") == ["ENSG1", "ENSG2"]
    assert network_jobs.load_job(job, "mouse") is None
    age(path, 30.9)
    assert network_jobs.load_job(job, "human") is not None
    age(path, 0.2)
    assert network_jobs.load_job(job, "human") is None


@pytest.mark.fast
@pytest.mark.parametrize("job", ["42", "..", "bad-id", str(uuid.uuid4()), uuid.uuid4().hex, "{%s}" % uuid.uuid4()])
def test_unknown_job_shows_expired_page(client, job):
    response = client.get(f"/vis_network/job/human/{job}")
    assert response.status_code == 404
    assert b"Please run it again" in response.content


@pytest.mark.fast
def test_uploaded_counts_become_a_job(client, jobs_path):
    table = b"id\ttpm\nENST00000269305\t5\nENST00000357654\t9\nENST00000000233\t1\n"
    response = client.post("/network_analysis/", {
        "option2": "1", "organism": "human", "transcript-count-max": "2",
        "gene-count-file": SimpleUploadedFile("counts.tsv", table)})
    assert response.status_code == 302
    job = response.url.rsplit("/", 1)[1]
    assert json.loads((jobs_path / f"{job}.json").read_text())["input"] == ["ENST00000357654", "ENST00000269305"]


@pytest.mark.fast
def test_downloads_stop_when_the_job_expires(client, jobs_path):
    genes = "ENSG00000141510\nENSG00000012048"
    page = client.post("/network_analysis/", {"option1": "1", "organism": "human", "input": genes}, follow=True)
    job = page.redirect_chain[-1][0].rsplit("/", 1)[1]
    links = re.findall(r'href="([^"]*/vis_network/jobs/[^"]+)"', page.content.decode())
    assert {link.rsplit(".", 1)[1] for link in links} == {"csv", "sif", "graphml"}
    for link in links:
        response = client.get(link)
        assert response.status_code == 200 and b"".join(response.streaming_content)
        assert job in response["Content-Disposition"]
        assert client.get(link.replace("/human/", "/mouse/")).status_code == 404
    assert client.get(f"/vis_network/jobs/human/{job}.json").status_code == 404
    age(jobs_path / f"{job}.json", 31.1)
    for link in links:
        response = client.get(link)
        assert response.status_code == 404 and b"Please run it again" in response.content
