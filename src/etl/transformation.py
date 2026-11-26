"""Document construction and enrichment from cleaned Olist tables.

MongoDB stores an enriched ``orders`` collection: bounded arrays for items,
sellers and payments are embedded because they are always read with the order.
High-cardinality/shared entities (customers, products, sellers, reviews) are
also kept in their own collections and referenced by their stable Olist id.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

import pandas as pd

from src.utils.helpers import is_missing, safe_float, safe_int

COLLECTIONS = ("customers", "products", "sellers", "reviews", "orders")


def _is_absent(value: Any) -> bool:
    """Detect None, pandas NA/NaT, NaN and empty strings."""
    if is_missing(value):
        return True
    try:
        missing = pd.isna(value)
    except (TypeError, ValueError):  # pragma: no cover - defensive
        return False
    return bool(missing) if not hasattr(missing, "__len__") else False


def _text(value: Any, default: str = "") -> str:
    """Return a stripped string or a default value."""
    if _is_absent(value):
        return default
    return str(value).strip()


def _number(value: Any, default: float | None = None) -> float | None:
    """Return a finite float or a default value."""
    if _is_absent(value):
        return default
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    return number if number == number and abs(number) != float("inf") else default


def _date(value: Any) -> datetime | None:
    """Return a Python datetime for pandas timestamps and ISO strings."""
    if _is_absent(value):
        return None
    if isinstance(value, pd.Timestamp):
        return value.to_pydatetime()
    if isinstance(value, datetime):
        return value
    try:
        converted = pd.to_datetime(value)
        return None if pd.isna(converted) else converted.to_pydatetime()
    except (TypeError, ValueError):  # pragma: no cover - defensive
        return None


def build_translation_lookup(translation: pd.DataFrame | None) -> dict[str, str]:
    """Map Portuguese category names to their English equivalents."""
    if translation is None or translation.empty:
        return {}
    return {
        _text(row["product_category_name"]): _text(row["product_category_name_english"])
        for _, row in translation.iterrows()
        if not is_missing(row.get("product_category_name"))
    }


def build_geo_lookup(geolocation: pd.DataFrame | None) -> dict[str, dict[str, float]]:
    """Average geolocation coordinates per ZIP prefix (one geo_point per customer)."""
    if geolocation is None or geolocation.empty:
        return {}
    grouped = geolocation.groupby("geolocation_zip_code_prefix", as_index=False).agg(
        lat=("geolocation_lat", "mean"),
        lon=("geolocation_lng", "mean"),
    )
    return {
        _text(row["geolocation_zip_code_prefix"]): {
            "lat": round(float(row["lat"]), 6),
            "lon": round(float(row["lon"]), 6),
        }
        for _, row in grouped.iterrows()
    }


def build_customer_lookup(customers: pd.DataFrame, geo_lookup: dict[str, dict[str, float]]) -> dict[str, dict[str, Any]]:
    """Build customer documents keyed by customer_id, with embedded location."""
    lookup: dict[str, dict[str, Any]] = {}
    for _, row in customers.iterrows():
        customer_id = _text(row["customer_id"])
        zip_prefix = _text(row.get("customer_zip_code_prefix"))
        location: dict[str, Any] = {
            "zip_code_prefix": zip_prefix,
            "city": _text(row.get("customer_city")),
            "state": _text(row.get("customer_state")),
        }
        geo = geo_lookup.get(zip_prefix)
        if geo:
            location["geo"] = geo
        lookup[customer_id] = {
            "_id": customer_id,
            "customer_id": customer_id,
            "customer_unique_id": _text(row.get("customer_unique_id")),
            "customer_location": location,
        }
    return lookup


def build_product_lookup(products: pd.DataFrame, translation_lookup: dict[str, str]) -> dict[str, dict[str, Any]]:
    """Build product documents keyed by product_id."""
    lookup: dict[str, dict[str, Any]] = {}
    for _, row in products.iterrows():
        product_id = _text(row["product_id"])
        category = _text(row.get("product_category_name"))
        lookup[product_id] = {
            "_id": product_id,
            "product_id": product_id,
            "product_category_name": category,
            "product_category_name_english": translation_lookup.get(category, category),
            "dimensions_cm": {
                "weight_g": _number(row.get("product_weight_g")),
                "length": _number(row.get("product_length_cm")),
                "height": _number(row.get("product_height_cm")),
                "width": _number(row.get("product_width_cm")),
            },
        }
    return lookup


def build_seller_lookup(sellers: pd.DataFrame) -> dict[str, dict[str, Any]]:
    """Build seller documents keyed by seller_id."""
    return {
        _text(row["seller_id"]): {
            "_id": _text(row["seller_id"]),
            "seller_id": _text(row["seller_id"]),
            "seller_zip_code_prefix": _text(row.get("seller_zip_code_prefix")),
            "seller_city": _text(row.get("seller_city")),
            "seller_state": _text(row.get("seller_state")),
        }
        for _, row in sellers.iterrows()
    }


def build_review_lookup(reviews: pd.DataFrame | None) -> dict[str, dict[str, Any]]:
    """Keep the most recent answer per order as the embedded review summary."""
    if reviews is None or reviews.empty:
        return {}
    ordered = reviews.sort_values(
        ["order_id", "review_answer_timestamp"],
        na_position="first",
        kind="stable",
    )
    lookup: dict[str, dict[str, Any]] = {}
    for _, row in ordered.iterrows():
        order_id = _text(row["order_id"])
        lookup[order_id] = {
            "review_id": _text(row.get("review_id")),
            "review_score": safe_int(row.get("review_score")),
            "review_comment_title": _text(row.get("review_comment_title")),
            "review_comment_message": _text(row.get("review_comment_message")),
            "review_creation_date": _date(row.get("review_creation_date")),
            "review_answer_timestamp": _date(row.get("review_answer_timestamp")),
        }
    return lookup


def build_review_documents(reviews: pd.DataFrame | None) -> list[dict[str, Any]]:
    """Build one standalone review document per review_id."""
    if reviews is None or reviews.empty:
        return []
    return [
        {
            "_id": _text(row["review_id"]),
            "review_id": _text(row["review_id"]),
            "order_id": _text(row["order_id"]),
            "review_score": safe_int(row.get("review_score")),
            "review_comment_title": _text(row.get("review_comment_title")),
            "review_comment_message": _text(row.get("review_comment_message")),
            "review_creation_date": _date(row.get("review_creation_date")),
            "review_answer_timestamp": _date(row.get("review_answer_timestamp")),
        }
        for _, row in reviews.iterrows()
    ]


def build_payment_lookup(payments: pd.DataFrame | None) -> dict[str, list[dict[str, Any]]]:
    """Group payment rows by order."""
    if payments is None or payments.empty:
        return {}
    lookup: dict[str, list[dict[str, Any]]] = {}
    for _, row in payments.iterrows():
        order_id = _text(row["order_id"])
        lookup.setdefault(order_id, []).append(
            {
                "payment_sequential": safe_int(row.get("payment_sequential"), 1),
                "payment_type": _text(row.get("payment_type"), "unknown"),
                "payment_installments": safe_int(row.get("payment_installments"), 1),
                "payment_value": round(safe_float(row.get("payment_value")), 2),
            }
        )
    for values in lookup.values():
        values.sort(key=lambda item: item["payment_sequential"])
    return lookup


def build_item_lookup(
    items: pd.DataFrame,
    product_lookup: dict[str, dict[str, Any]],
) -> dict[str, list[dict[str, Any]]]:
    """Group order items with their product label, keyed by order."""
    lookup: dict[str, list[dict[str, Any]]] = {}
    for _, row in items.iterrows():
        order_id = _text(row["order_id"])
        product_id = _text(row.get("product_id"))
        product = product_lookup.get(product_id, {})
        lookup.setdefault(order_id, []).append(
            {
                "order_item_id": safe_int(row.get("order_item_id"), 1),
                "product_id": product_id,
                "product_category": product.get("product_category_name_english", ""),
                "product_category_portuguese": product.get("product_category_name", ""),
                "price": round(safe_float(row.get("price")), 2),
                "freight_value": round(safe_float(row.get("freight_value")), 2),
                "shipping_limit_date": _date(row.get("shipping_limit_date")),
            }
        )
    for values in lookup.values():
        values.sort(key=lambda item: item["order_item_id"])
    return lookup


def compute_delivery_metrics(order: dict[str, Any]) -> dict[str, Any]:
    """Compute delivery delay, shipping duration and punctuality flags.

    A positive ``delivery_delay_days`` means the order was delivered late.
    """
    purchased = _date(order.get("order_purchase_timestamp"))
    delivered = _date(order.get("order_delivered_customer_date"))
    estimated = _date(order.get("order_estimated_delivery_date"))

    delay_days: int | None = None
    shipping_days: int | None = None
    if delivered and estimated:
        delay_days = (delivered.date() - estimated.date()).days
    if delivered and purchased:
        shipping_days = (delivered.date() - purchased.date()).days

    return {
        "delivery_delay_days": delay_days,
        "shipping_days": shipping_days,
        "is_delivered": delivered is not None,
        "has_delivery_delay": None if delay_days is None else delay_days > 0,
    }


def build_order_document(
    order_row: pd.Series,
    *,
    items_by_order: dict[str, list[dict[str, Any]]],
    payments_by_order: dict[str, list[dict[str, Any]]],
    reviews_by_order: dict[str, dict[str, Any]],
    customer_lookup: dict[str, dict[str, Any]],
    seller_lookup: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Build one enriched order document with bounded embedded arrays."""
    order_id = _text(order_row["order_id"])
    customer_id = _text(order_row.get("customer_id"))
    customer = customer_lookup.get(customer_id, {})
    items = items_by_order.get(order_id, [])
    payments = payments_by_order.get(order_id, [])
    review = reviews_by_order.get(order_id)

    seller_ids: list[str] = []
    sellers: list[dict[str, Any]] = []
    for item in items:
        # Seller id is stored on the raw item; recover it from the seller list is
        # not possible here, so the caller enriches items before calling.
        seller_id = item.get("seller_id")
        if not seller_id or seller_id in seller_ids:
            continue
        seller_ids.append(seller_id)
        seller = seller_lookup.get(seller_id, {"seller_id": seller_id})
        sellers.append(
            {
                "seller_id": seller_id,
                "seller_city": seller.get("seller_city", ""),
                "seller_state": seller.get("seller_state", ""),
            }
        )

    total_order_value = round(sum(item["price"] for item in items), 2)
    total_freight_value = round(sum(item["freight_value"] for item in items), 2)
    categories = sorted({item["product_category"] for item in items if item["product_category"]})

    document: dict[str, Any] = {
        "_id": order_id,
        "order_id": order_id,
        "customer_id": customer_id,
        "customer_unique_id": customer.get("customer_unique_id", ""),
        "customer_location": customer.get("customer_location", {}),
        "customer_state": customer.get("customer_location", {}).get("state", ""),
        "order_status": _text(order_row.get("order_status"), "unknown"),
        "order_purchase_timestamp": _date(order_row.get("order_purchase_timestamp")),
        "order_approved_at": _date(order_row.get("order_approved_at")),
        "order_delivered_carrier_date": _date(order_row.get("order_delivered_carrier_date")),
        "order_delivered_customer_date": _date(order_row.get("order_delivered_customer_date")),
        "order_estimated_delivery_date": _date(order_row.get("order_estimated_delivery_date")),
        "products": [dict(item) for item in items],
        "sellers": sellers,
        "payment_information": payments,
        "payment_methods": sorted({payment["payment_type"] for payment in payments}),
        "total_payment_value": round(sum(payment["payment_value"] for payment in payments), 2),
        "review_information": review,
        "review_score": review["review_score"] if review else None,
        "total_order_value": total_order_value,
        "total_freight_value": total_freight_value,
        "product_categories": categories,
        "item_count": len(items),
    }
    document.update(compute_delivery_metrics(document))
    return document


def build_all_documents(cleaned: dict[str, pd.DataFrame]) -> dict[str, list[dict[str, Any]]]:
    """Build documents for all five MongoDB collections.

    Only order items carry the seller_id, so it is added to the enriched item
    list before order documents are assembled.
    """
    translation_lookup = build_translation_lookup(cleaned.get("translation"))
    geo_lookup = build_geo_lookup(cleaned.get("geolocation"))
    customer_lookup = build_customer_lookup(cleaned["customers"], geo_lookup)
    product_lookup = build_product_lookup(cleaned["products"], translation_lookup)
    seller_lookup = build_seller_lookup(cleaned["sellers"])
    review_lookup = build_review_lookup(cleaned.get("reviews"))
    payment_lookup = build_payment_lookup(cleaned.get("payments"))

    items_by_order = build_item_lookup(cleaned["order_items"], product_lookup)
    # The raw item table is the only source of the item -> seller relation.
    # Key by (order_id, order_item_id) instead of relying on CSV row order.
    item_sellers: dict[tuple[str, int], str] = {}
    for _, row in cleaned["order_items"].iterrows():
        key = (_text(row["order_id"]), safe_int(row.get("order_item_id"), 1))
        item_sellers[key] = _text(row.get("seller_id"))
    for order_id, items in items_by_order.items():
        for item in items:
            item["seller_id"] = item_sellers.get(
                (order_id, safe_int(item.get("order_item_id"), 1)), ""
            )

    orders = [
        build_order_document(
            row,
            items_by_order=items_by_order,
            payments_by_order=payment_lookup,
            reviews_by_order=review_lookup,
            customer_lookup=customer_lookup,
            seller_lookup=seller_lookup,
        )
        for _, row in cleaned["orders"].iterrows()
    ]

    return {
        "customers": list(customer_lookup.values()),
        "products": list(product_lookup.values()),
        "sellers": list(seller_lookup.values()),
        "reviews": build_review_documents(cleaned.get("reviews")),
        "orders": orders,
    }
