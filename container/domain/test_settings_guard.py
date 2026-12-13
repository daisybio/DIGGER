import importlib

import pytest


@pytest.fixture
def production(monkeypatch):
    monkeypatch.delenv("DEBUG", raising=False)
    monkeypatch.delenv("ALLOWED_HOSTS", raising=False)
    return importlib.reload(importlib.import_module("DomainExplorer.settings.production"))


@pytest.mark.fast
def test_production_defaults_are_locked_down(production):
    assert production.DEBUG is False
    assert "*" not in production.ALLOWED_HOSTS
    assert production.ALLOWED_HOSTS == ["exbio.wzw.tum.de"]


@pytest.mark.fast
def test_production_allowed_hosts_come_from_env(monkeypatch):
    monkeypatch.setenv("ALLOWED_HOSTS", "a.example, b.example")
    prod = importlib.reload(importlib.import_module("DomainExplorer.settings.production"))
    assert prod.ALLOWED_HOSTS == ["a.example", "b.example"]


@pytest.mark.fast
def test_handoff_secret_is_never_empty():
    from django.conf import settings
    assert len(settings.HIPPIE_HANDOFF_SECRET) >= 20
