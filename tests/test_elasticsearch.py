"""Elasticsearch mapping, transformation and query file tests."""

from __future__ import annotations

import json

import pytest

from src.config.settings import settings
from src.elasticsearch.mappings import expected_fields, load_index_body, validate_document
from src.elasticsearch.queries import validate_query_files
from src.etl.mongo_to_elasticsearch import transform_for_es
from src.kibana.setup_dashboard import build_saved_objects


def test_mapping_declares_expected_types() -> None:
    properties = load_index_body()["mappings"]["properties"]
    assert properties["order_id"]["type"] == "keyword"
    assert properties["order_purchase_timestamp"]["type"] == "date"
    assert properties["products"]["type"] == "nested"
    assert properties["payment_information"]["type"] == "nested"
    assert properties["customer_location"]["properties"]["geo"]["type"] == "geo_point"
    assert properties["total_order_value"]["type"] == "float"
    assert properties["has_delivery_delay"]["type"] == "boolean"


def test_transform_for_es_produces_valid_document(documents: dict) -> None:
    order = next(item for item in documents["orders"] if item["order_id"] == "O1")
    source = transform_for_es(order)
    assert validate_document(source) == []
    assert source["order_id"] == "O1"
    assert source["product_ids"] == ["P1", "P2"]
    assert source["customer_location"]["geo"] == {"lat": -23.5, "lon": -46.6}
    assert source["order_purchase_timestamp"].startswith("2018-01-01T10:00:00")
    assert "furniture" in source["search_text"]
    assert set(source).issubset(expected_fields())


def test_transform_for_es_ignores_invalid_geo(documents: dict) -> None:
    order = next(item for item in documents["orders"] if item["order_id"] == "O1")
    order["customer_location"]["geo"] = {"lat": 45.0, "lon": 2.0}
    source = transform_for_es(order)
    assert "geo" not in source["customer_location"]


def test_transform_rejects_missing_order_id() -> None:
    with pytest.raises(ValueError):
        transform_for_es({"products": []})


def test_query_files_contain_twenty_valid_queries() -> None:
    assert validate_query_files() == {"simple": 10, "advanced": 10}


def test_kibana_export_has_dashboard_and_fourteen_panels() -> None:
    objects = build_saved_objects()
    ids = [item["id"] for item in objects]
    assert len(ids) == len(set(ids))
    assert len(objects) == 19
    visualizations = [item for item in objects if item["type"] == "visualization"]
    chart_types: set[str] = set()
    for item in visualizations:
        state = json.loads(item["attributes"]["visState"])
        if state["type"] == "metrics":
            chart_types.update(
                series["chart_type"] for series in state["params"]["series"]
            )
        else:
            chart_types.add(state["type"])
    # TSVB provides metric/line/bar ; legacy pie and table complete the set.
    assert chart_types == {"metric", "line", "bar", "pie", "table"}
    dashboard = next(item for item in objects if item["type"] == "dashboard")
    panels = json.loads(dashboard["attributes"]["panelsJSON"])
    assert dashboard["attributes"]["title"] == "E-COMMERCE BUSINESS ANALYTICS"
    assert dashboard["attributes"]["timeRestore"] is True
    assert dashboard["attributes"]["timeFrom"].startswith("2016-01-01")
    assert len(panels) == 14

    # The checked-in NDJSON must stay in sync with the in-memory generator.
    export_path = settings.project_root / "kibana" / "exports" / "ecommerce_dashboard.ndjson"
    exported = [json.loads(line) for line in export_path.read_text(encoding="utf-8").splitlines() if line]
    assert len(exported) == 19
    assert [item["id"] for item in exported] == ids
    exported_dashboard = next(item for item in exported if item["type"] == "dashboard")
    assert len(json.loads(exported_dashboard["attributes"]["panelsJSON"])) == 14
