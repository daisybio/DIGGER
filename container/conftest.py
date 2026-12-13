import os

import pytest
from django.conf import settings


@pytest.fixture(scope="session")
def django_db_setup():
    """Run django_db tests against the imported run/dev.sqlite3.

    Process/ code runs raw SQL on tables that only `manage.py import_datasets` creates, and
    pytest-django's throwaway test database does not have them. Each test still runs in a rolled-back transaction.
    """
    path = os.path.join(settings.PROJECT_ROOT, "run", "dev.sqlite3")
    if not os.path.exists(path):
        pytest.exit(f"{path} missing: run `python manage.py migrate && python manage.py import_datasets` first", 2)
