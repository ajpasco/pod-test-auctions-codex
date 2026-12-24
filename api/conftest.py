import pytest

from database_test_support import guard_test_connections


@pytest.fixture(autouse=True)
def guard_database_opening():
    with guard_test_connections():
        yield
