"""Shared pytest option: --data <folder with the source CSV files> (optional)."""

import pytest


def pytest_addoption(parser):
    parser.addoption("--data", default=None, help="folder with the source CSV files")


@pytest.fixture(scope="session")
def data_dir(request):
    return request.config.getoption("--data")
