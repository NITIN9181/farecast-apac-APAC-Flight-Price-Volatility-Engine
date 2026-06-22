from __future__ import annotations

from datetime import date
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from api.cache import clear_all
from api.main import app


@pytest.fixture(autouse=True)
def clear_cache_and_env(monkeypatch):
    clear_all()
    monkeypatch.setenv("GCP_PROJECT", "test-project")
    monkeypatch.setenv("DBT_GCP_PROJECT", "test-project")


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def mock_bq():
    def _make_mock_bq(return_data: dict | None = None):
        mock = MagicMock()

        def _rows(rows_list):
            result = MagicMock()
            result.result.return_value = rows_list
            return result

        def _single_row(row_dict):
            row = MagicMock()
            for k, v in row_dict.items():
                setattr(row, k, v)
            row.__getitem__ = lambda self, key: self.__getattribute__(key)
            return row

        if return_data is not None:
            mock.query.return_value = _rows([_single_row(return_data)])
        return mock

    return _make_mock_bq


@pytest.fixture
def sample_prediction():
    return {
        "route": "SIN-KUL",
        "departure_date": date(2026, 7, 15),
        "predicted_class": "UP",
        "confidence": 0.82,
    }
