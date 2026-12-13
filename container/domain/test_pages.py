import pytest

TP53 = "ENSG00000141510"
TP53_CANONICAL = "ENST00000269305"


@pytest.mark.fast
def test_gene_page_lists_transcripts_and_hippie_link(client):
    r = client.get(f"/ID/gene/human/{TP53}/")
    assert r.status_code == 200
    body = r.content.decode()
    assert TP53_CANONICAL in body
    assert "HIPPIE" in body


@pytest.mark.fast
@pytest.mark.django_db
def test_transcript_page_renders(client):
    r = client.get(f"/ID/human/{TP53_CANONICAL}")
    assert r.status_code == 200
    assert TP53_CANONICAL in r.content.decode()


@pytest.mark.fast
def test_unknown_organism_gene_page_is_404(client):
    assert client.get(f"/ID/gene/nonexistent/{TP53}/").status_code == 404


@pytest.mark.fast
def test_network_analysis_form_renders(client):
    assert client.get("/network_analysis/").status_code == 200
