"""Uruchomienie: pip install pytest && pytest test_functions.py"""

import pytest
from cloudevents.http import CloudEvent

import functions


@pytest.mark.parametrize("filename, loaded", [
    ("003_loading_data_from_www_page_to_bq/orders.csv", True),
    ("002_etl_data_fusion_airflow_bq/employee_data.csv", False),
])
def test_loads_only_files_from_own_prefix(monkeypatch, filename, loaded):
    calls = []
    monkeypatch.setattr(functions, "load_bq", calls.append)
    event = CloudEvent(
        {"type": "google.cloud.storage.object.v1.finalized", "source": "test"},
        {"name": filename, "bucket": "b", "metageneration": "1", "timeCreated": "t", "updated": "t"},
    )

    functions.hello_gcs(event)

    assert calls == ([filename] if loaded else [])
