"""Shared pytest configuration for pygutenberg tests."""
import os

import pytest

import pygutenberg

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")


@pytest.fixture(autouse=True)
def _no_throttle():
    """Disable the polite delay so offline tests run instantly."""
    pygutenberg.set_delay(0.0)
    yield


@pytest.fixture
def catalog_csv():
    return os.path.join(FIXTURES, "pg_catalog_sample.csv")


@pytest.fixture
def catalog_csv_gz():
    return os.path.join(FIXTURES, "pg_catalog_sample.csv.gz")


@pytest.fixture
def catalog_csv_multiline():
    """Real rows from the live PG catalog whose ``Title`` field embeds a
    literal newline (e.g. subtitle on a second physical line)."""
    return os.path.join(FIXTURES, "pg_catalog_multiline_sample.csv")


@pytest.fixture
def sample_text():
    with open(os.path.join(FIXTURES, "pg_sample.txt"), encoding="utf-8") as fh:
        return fh.read()
