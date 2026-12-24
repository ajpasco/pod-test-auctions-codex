from app.db import isolation


def pytest_configure():
    isolation.require_for_tests = True


def pytest_unconfigure():
    isolation.require_for_tests = False
