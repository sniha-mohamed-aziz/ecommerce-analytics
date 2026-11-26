"""Dataset validation and cleaning tests (no services required)."""

from __future__ import annotations

import pandas as pd

from src.etl.cleaning import clean_items, clean_orders
from src.ingestion.load_dataset import DATASET_SPECS
from src.ingestion.validate_dataset import validate_dataset


def test_validate_dataset_reports_all_missing_files(tmp_path) -> None:
    result = validate_dataset(tmp_path)
    assert result.ok is False
    assert len(result.missing) == 7
    assert len(result.optional_missing) == 2
    assert result.row_counts == {}


def test_validate_dataset_accepts_complete_dataset(tmp_path) -> None:
    for spec in DATASET_SPECS.values():
        frame = pd.DataFrame([{column: "x" for column in spec.required_columns}])
        frame.to_csv(tmp_path / spec.filename, index=False)
    result = validate_dataset(tmp_path)
    assert result.ok is True
    assert len(result.present) == 9
    assert all(count == 1 for count in result.row_counts.values())


def test_validate_dataset_detects_missing_columns(tmp_path) -> None:
    for spec in DATASET_SPECS.values():
        pd.DataFrame([{"wrong_column": "x"}]).to_csv(tmp_path / spec.filename, index=False)
    result = validate_dataset(tmp_path)
    assert result.ok is False
    assert len(result.errors) == 9


def test_clean_orders_drops_rows_without_purchase_date() -> None:
    frame = pd.DataFrame([
        {"order_id": "O1", "customer_id": "C1", "order_purchase_timestamp": "2018-01-01 10:00:00"},
        {"order_id": "O2", "customer_id": "C2", "order_purchase_timestamp": None},
    ])
    cleaned, report = clean_orders(frame)
    assert len(cleaned) == 1
    assert report.invalid_rows_dropped == 1
    assert cleaned["order_purchase_timestamp"].dtype.kind == "M"


def test_clean_items_removes_duplicates_and_negative_prices() -> None:
    valid = {"order_id": "O1", "order_item_id": "1", "product_id": "P1", "seller_id": "S1",
             "price": "10", "freight_value": "2"}
    frame = pd.DataFrame([
        valid,
        valid,
        {**valid, "order_item_id": "2", "price": "-5"},
        {**valid, "order_item_id": "3", "price": "abc"},
    ])
    cleaned, report = clean_items(frame)
    assert len(cleaned) == 1
    assert report.duplicates_removed == 1
    assert report.invalid_rows_dropped == 2
