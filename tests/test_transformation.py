"""Document construction, metrics and idempotence tests."""

from __future__ import annotations

from src.etl.transformation import build_all_documents, build_order_document, compute_delivery_metrics


def test_compute_delivery_metrics_late_on_time_and_missing() -> None:
    late = compute_delivery_metrics({
        "order_purchase_timestamp": "2018-01-01T10:00:00",
        "order_delivered_customer_date": "2018-01-05T10:00:00",
        "order_estimated_delivery_date": "2018-01-04T10:00:00",
    })
    assert late["delivery_delay_days"] == 1
    assert late["has_delivery_delay"] is True
    assert late["shipping_days"] == 4

    early = compute_delivery_metrics({
        "order_purchase_timestamp": "2018-01-01T10:00:00",
        "order_delivered_customer_date": "2018-01-03T10:00:00",
        "order_estimated_delivery_date": "2018-01-04T10:00:00",
    })
    assert early["delivery_delay_days"] == -1
    assert early["has_delivery_delay"] is False

    missing = compute_delivery_metrics({"order_purchase_timestamp": "2018-01-01T10:00:00"})
    assert missing["delivery_delay_days"] is None
    assert missing["is_delivered"] is False


def test_enriched_order_document(documents: dict) -> None:
    order = next(item for item in documents["orders"] if item["order_id"] == "O1")
    assert order["_id"] == "O1"
    assert order["total_order_value"] == 15.5
    assert order["total_freight_value"] == 3.0
    assert order["product_categories"] == ["beauty", "furniture"]
    assert len(order["sellers"]) == 2
    assert order["review_score"] == 5
    assert order["customer_location"]["geo"]["lat"] == -23.5
    assert [product["seller_id"] for product in order["products"]] == ["S1", "S2"]


def test_referenced_collections_have_stable_ids(documents: dict) -> None:
    assert {item["_id"] for item in documents["customers"]} == {"C1", "C2"}
    assert {item["_id"] for item in documents["products"]} == {"P1", "P2"}
    assert {item["_id"] for item in documents["sellers"]} == {"S1", "S2"}
    assert {item["_id"] for item in documents["reviews"]} == {"R1"}


def test_build_documents_is_deterministic(cleaned_frames: dict) -> None:
    first = build_all_documents(cleaned_frames)
    second = build_all_documents(cleaned_frames)
    assert [item["_id"] for item in first["orders"]] == [item["_id"] for item in second["orders"]]
    assert first["orders"] == second["orders"]


def test_order_document_handles_missing_review(raw_frames: dict, cleaned_frames: dict) -> None:
    order = build_order_document(
        cleaned_frames["orders"].iloc[1],
        items_by_order={"O2": []},
        payments_by_order={},
        reviews_by_order={},
        customer_lookup={},
        seller_lookup={},
    )
    assert order["review_information"] is None
    assert order["review_score"] is None
    assert order["item_count"] == 0
