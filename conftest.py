"""Global pytest configuration.

Async ORM calls run their DB work in asgiref's thread-sensitive executor, which
can leave a backend connected to the (per-worker) test database that Django no
longer tracks. pytest-django then can't ``DROP DATABASE`` at session end
("is being accessed by other users"). We terminate any lingering backend to the
test database just before teardown. Depending on ``django_db_setup`` makes this
fixture tear down first (reverse setup order), i.e. before the DB is destroyed.
"""

import psycopg
import pytest
from django.db import connections


@pytest.fixture(scope="session", autouse=True)
def _terminate_lingering_backends(django_db_setup, django_db_blocker):
    yield

    settings_dict = connections["default"].settings_dict
    # Only relevant for Postgres; SQLite (default) has no lingering backends.
    if "postgresql" not in settings_dict.get("ENGINE", ""):
        return
    test_db_name = settings_dict.get("NAME")
    if not test_db_name:
        return

    dsn = (
        f"host={settings_dict['HOST']} port={settings_dict['PORT']} "
        f"user={settings_dict['USER']} password={settings_dict['PASSWORD']} "
        "dbname=postgres"
    )
    try:
        with psycopg.connect(dsn, autocommit=True) as conn:
            conn.execute(
                "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                "WHERE datname = %s AND pid <> pg_backend_pid()",
                (test_db_name,),
            )
    except Exception:
        pass  # best-effort cleanup; never fail the run over teardown noise
