"""Shared synthetic fixtures for unit tests (never used for real analytics)."""

from __future__ import annotations

import pandas as pd
import pytest

from src.etl.cleaning import clean_all
from src.etl.transformation import build_all_documents


@pytest.fixture()
def raw_frames() -> dict[str, pd.DataFrame]:
    """Minimal Olist-shaped tables used to exercise transformations."""
    return {
        "orders": pd.DataFrame([
            {
                "order_id": "O1", "customer_id": "C1", "order_status": "delivered",
                "order_purchase_timestamp": "2018-01-01 10:00:00",
                "order_approved_at": "2018-01-01 11:00:00",
                "order_delivered_carrier_date": "2018-01-02 10:00:00",
                "order_delivered_customer_date": "2018-01-05 10:00:00",
                "order_estimated_delivery_date": "2018-01-04 10:00:00",
            },
            {
                "order_id": "O2", "customer_id": "C2", "order_status": "canceled",
                "order_purchase_timestamp": "2018-02-01 10:00:00",
                "order_approved_at": None, "order_delivered_carrier_date": None,
                "order_delivered_customer_date": None,
                "order_estimated_delivery_date": "2018-02-10 10:00:00",
            },
        ]),
        "customers": pd.DataFrame([
            {"customer_id": "C1", "customer_unique_id": "U1", "customer_zip_code_prefix": "123", "customer_city": "Sao Paulo", "customer_state": "SP"},
            {"customer_id": "C2", "customer_unique_id": "U2", "customer_zip_code_prefix": "999", "customer_city": "Recife", "customer_state": "PE"},
        ]),
        "order_items": pd.DataFrame([
            {"order_id": "O1", "order_item_id": "1", "product_id": "P1", "seller_id": "S1", "shipping_limit_date": "2018-01-03 10:00:00", "price": "10.50", "freight_value": "2.00"},
            {"order_id": "O1", "order_item_id": "2", "product_id": "P2", "seller_id": "S2", "shipping_limit_date": "2018-01-03 10:00:00", "price": "5.00", "freight_value": "1.00"},
            {"order_id": "O2", "order_item_id": "1", "product_id": "P1", "seller_id": "S1", "shipping_limit_date": "2018-02-03 10:00:00", "price": "7.25", "freight_value": "0.50"},
        ]),
        "products": pd.DataFrame([
            {"product_id": "P1", "product_category_name": "moveis", "product_weight_g": "100", "product_length_cm": "10", "product_height_cm": "5", "product_width_cm": "8"},
            {"product_id": "P2", "product_category_name": "beleza", "product_weight_g": None, "product_length_cm": None, "product_height_cm": None, "product_width_cm": None},
        ]),
        "sellers": pd.DataFrame([
            {"seller_id": "S1", "seller_zip_code_prefix": "111", "seller_city": "Campinas", "seller_state": "SP"},
            {"seller_id": "S2", "seller_zip_code_prefix": "222", "seller_city": "Curitiba", "seller_state": "PR"},
        ]),
        "payments": pd.DataFrame([
            {"order_id": "O1", "payment_sequential": "1", "payment_type": "credit_card", "payment_installments": "3", "payment_value": "18.50"},
            {"order_id": "O2", "payment_sequential": "1", "payment_type": "voucher", "payment_installments": "1", "payment_value": "7.75"},
        ]),
        "reviews": pd.DataFrame([
            {"review_id": "R1", "order_id": "O1", "review_score": "5", "review_comment_title": "Great", "review_comment_message": "Fast",
             "review_creation_date": "2018-01-06 10:00:00", "review_answer_timestamp": "2018-01-07 10:00:00"},
        ]),
        "translation": pd.DataFrame([
            {"product_category_name": "moveis", "product_category_name_english": "furniture"},
            {"product_category_name": "beleza", "product_category_name_english": "beauty"},
        ]),
        "geolocation": pd.DataFrame([
            {"geolocation_zip_code_prefix": "123", "geolocation_lat": "-23.5", "geolocation_lng": "-46.6", "geolocation_city": "Sao Paulo", "geolocation_state": "SP"},
        ]),
    }


@pytest.fixture()
def cleaned_frames(raw_frames: dict) -> dict:
    """Cleaned version of the synthetic tables."""
    cleaned, _ = clean_all(raw_frames)
    return cleaned


@pytest.fixture()
def documents(cleaned_frames: dict) -> dict:
    """MongoDB documents built from the synthetic tables."""
    return build_all_documents(cleaned_frames)
