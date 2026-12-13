import json
import time
from unittest import mock

import pytest
from django.conf import settings
from django.core import signing
from django.urls import reverse

IDS = ["ENSG00000141510", "ENSG00000012048"]


def token(payload, age=0):
    with mock.patch("time.time", return_value=time.time() - age):
        return signing.dumps(payload, key=settings.HIPPIE_HANDOFF_SECRET, salt="hippie-handoff")


def get(client, tok):
    return client.get(reverse("receive-token"), {"token": tok})


@pytest.mark.fast
def test_valid_token_redirects_to_result_page(client):
    r = get(client, token({"organism": "human", "input": IDS}))
    assert r.status_code == 302
    assert r.url.startswith("/vis_network/job/human/")


@pytest.mark.fast
def test_expired_token_is_rejected(client):
    assert get(client, token({"organism": "human", "input": IDS}, age=1000)).status_code == 400


@pytest.mark.fast
def test_tampered_token_is_rejected(client):
    tok = token({"organism": "human", "input": IDS})
    assert get(client, tok[:-2] + ("aa" if tok[-2:] != "aa" else "bb")).status_code == 400


@pytest.mark.fast
def test_token_signed_with_other_salt_is_rejected(client):
    tok = signing.dumps({"organism": "human", "input": IDS}, key=settings.HIPPIE_HANDOFF_SECRET, salt="other")
    assert get(client, tok).status_code == 400


@pytest.mark.fast
def test_unknown_organism_is_404(client):
    assert get(client, token({"organism": "human; DROP TABLE x", "input": IDS})).status_code == 404


@pytest.mark.fast
@pytest.mark.parametrize("ids", [[], ["ENSG00000141510"], ["ENSG00000141510"] * 2])
def test_invalid_input_is_400(client, ids):
    assert get(client, token({"organism": "human", "input": ids})).status_code == 400


@pytest.mark.parametrize("seed", [pytest.param(i, marks=pytest.mark.fast) if i < 2 else i for i in range(10)])
def test_mixed_valid_and_invalid_ids_is_400(client, seed):
    ids = IDS + [f"BAD{seed}{i}" for i in range(5)]
    assert get(client, token({"organism": "human", "input": ids})).status_code == 400


@pytest.mark.fast
def test_missing_token_is_400(client):
    assert client.get(reverse("receive-token")).status_code == 400


@pytest.mark.parametrize("seed", [pytest.param(i, marks=pytest.mark.fast) if i < 2 else i for i in range(10)])
def test_network_form_rejects_mixed_valid_and_invalid_ids(client, seed):
    ids = IDS + [f"BAD{seed}{i}" for i in range(5)]
    r = client.post(reverse("network-analysis"), {"option1": "1", "organism": "human", "input": "\n".join(ids)})
    assert r.status_code == 200
