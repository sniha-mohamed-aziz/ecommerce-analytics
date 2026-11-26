"""Idempotent MongoDB -> Elasticsearch synchronization pipeline."""

from __future__ import annotations

import argparse
from datetime import datetime
from typing import Any, Iterator

from elasticsearch.helpers import streaming_bulk
from pymongo.cursor import Cursor

from src.config.settings import settings
from src.elasticsearch.connection import ElasticsearchClient
from src.elasticsearch.index_manager import create_index, document_count, refresh_index
from src.elasticsearch.mappings import validate_document
from src.mongodb.connection import MongoDBClient
from src.utils.helpers import is_missing, to_builtin
from src.utils.logger import get_logger

logger = get_logger(__name__)

DATE_FIELDS = (
    "order_purchase_timestamp",
    "order_approved_at",
    "order_delivered_carrier_date",
    "order_delivered_customer_date",
    "order_estimated_delivery_date",
)


def _iso(value: Any) -> str | None:
    """Normalize a datetime-like value to an ISO-8601 string."""
    if is_missing(value):
        return None
    if isinstance(value, datetime):
        return value.isoformat()
    try:
        import pandas as pd

        converted = pd.to_datetime(value)
        return None if pd.isna(converted) else converted.to_pydatetime().isoformat()
    except (TypeError, ValueError):  # pragma: no cover - defensive
        return None


def _text(value: Any, default: str = "") -> str:
    """Return a string for a scalar value, with an optional default."""
    if is_missing(value):
        return default
    return str(value).strip()


def transform_for_es(mongo_order: dict[str, Any]) -> dict[str, Any]:
    """Convert one enriched MongoDB order into an Elasticsearch source document.

    Only fields declared in the explicit mapping are emitted. ``order_id`` is
    used as the Elasticsearch document id by the indexing action.
    """
    order_id = _text(mongo_order.get("order_id"))
    if not order_id:
        raise ValueError("Document MongoDB sans order_id")

    document: dict[str, Any] = {
        "order_id": order_id,
        "customer_id": _text(mongo_order.get("customer_id")),
        "customer_unique_id": _text(mongo_order.get("customer_unique_id")),
        "customer_state": _text(mongo_order.get("customer_state")),
        "order_status": _text(mongo_order.get("order_status"), "unknown"),
        "payment_methods": [str(value) for value in mongo_order.get("payment_methods", []) if value],
        "product_categories": [str(value) for value in mongo_order.get("product_categories", []) if value],
        "product_ids": [
            _text(product.get("product_id"))
            for product in mongo_order.get("products", [])
            if _text(product.get("product_id"))
        ],
        "seller_ids": [
            _text(seller.get("seller_id"))
            for seller in mongo_order.get("sellers", [])
            if _text(seller.get("seller_id"))
        ],
        "item_count": int(mongo_order.get("item_count") or 0),
        "total_order_value": float(mongo_order.get("total_order_value") or 0.0),
        "total_payment_value": float(mongo_order.get("total_payment_value") or 0.0),
        "total_freight_value": float(mongo_order.get("total_freight_value") or 0.0),
        "review_score": mongo_order.get("review_score"),
        "delivery_delay_days": mongo_order.get("delivery_delay_days"),
        "shipping_days": mongo_order.get("shipping_days"),
        "is_delivered": bool(mongo_order.get("is_delivered")),
        "has_delivery_delay": mongo_order.get("has_delivery_delay"),
    }

    for field in DATE_FIELDS:
        normalized = _iso(mongo_order.get(field))
        if normalized:
            document[field] = normalized

    location = mongo_order.get("customer_location") or {}
    customer_location: dict[str, Any] = {
        "zip_code_prefix": _text(location.get("zip_code_prefix")),
        "city": _text(location.get("customer_city") or location.get("city")),
        "state": _text(location.get("customer_state") or location.get("state")),
    }
    geo = location.get("geo") or {}
    if isinstance(geo, dict) and "lat" in geo and "lon" in geo:
        try:
            lat, lon = float(geo["lat"]), float(geo["lon"])
            if -35 <= lat <= 5 and -75 <= lon <= -34:
                customer_location["geo"] = {"lat": lat, "lon": lon}
        except (TypeError, ValueError):
            pass
    document["customer_location"] = customer_location

    document["products"] = [
        {
            "order_item_id": int(product.get("order_item_id") or 0),
            "product_id": _text(product.get("product_id")),
            "product_category": _text(product.get("product_category")),
            "product_category_portuguese": _text(product.get("product_category_portuguese")),
            "seller_id": _text(product.get("seller_id")),
            "price": float(product.get("price") or 0.0),
            "freight_value": float(product.get("freight_value") or 0.0),
            **({"shipping_limit_date": _iso(product["shipping_limit_date"])} if _iso(product.get("shipping_limit_date")) else {}),
        }
        for product in mongo_order.get("products", [])
    ]

    document["sellers"] = [
        {
            "seller_id": _text(seller.get("seller_id")),
            "seller_city": _text(seller.get("seller_city")),
            "seller_state": _text(seller.get("seller_state")),
        }
        for seller in mongo_order.get("sellers", [])
    ]

    document["payment_information"] = [
        {
            "payment_sequential": int(payment.get("payment_sequential") or 0),
            "payment_type": _text(payment.get("payment_type"), "unknown"),
            "payment_installments": int(payment.get("payment_installments") or 1),
            "payment_value": float(payment.get("payment_value") or 0.0),
        }
        for payment in mongo_order.get("payment_information", [])
    ]

    review = mongo_order.get("review_information")
    if isinstance(review, dict):
        document["review_information"] = {
            "review_id": _text(review.get("review_id")),
            "review_score": review.get("review_score"),
            "review_comment_title": _text(review.get("review_comment_title")),
            "review_comment_message": _text(review.get("review_comment_message")),
            **({"review_creation_date": _iso(review["review_creation_date"])} if _iso(review.get("review_creation_date")) else {}),
            **({"review_answer_timestamp": _iso(review["review_answer_timestamp"])} if _iso(review.get("review_answer_timestamp")) else {}),
        }

    search_parts = [
        order_id,
        document["order_status"],
        customer_location["city"],
        customer_location["state"],
        *document["product_categories"],
        *document["payment_methods"],
    ]
    document["search_text"] = " ".join(dict.fromkeys(part for part in search_parts if part))

    unknown = validate_document(document)
    if unknown:
        raise ValueError(f"Champs absents du mapping Elasticsearch : {unknown}")
    return to_builtin(document)


def iter_mongo_orders(batch_size: int | None = None) -> Iterator[dict[str, Any]]:
    """Yield enriched orders from MongoDB."""
    with MongoDBClient() as connection:
        cursor: Cursor = connection.db.orders.find({}, {"_id": 0}).batch_size(batch_size or settings.bulk_batch_size)
        yield from cursor


def mongo_order_count() -> int:
    """Return the number of orders in MongoDB."""
    with MongoDBClient() as connection:
        return int(connection.db.orders.estimated_document_count())


def sync_orders(recreate: bool = False, max_docs: int | None = None) -> dict[str, int]:
    """Synchronize MongoDB orders into Elasticsearch.

    Document ids are the Olist order ids, so re-running the ETL updates the
    same documents instead of creating duplicates.
    """
    index = create_index(recreate=recreate)
    total = 0
    succeeded = 0
    failures = 0

    with ElasticsearchClient() as connection:
        assert connection.client is not None

        def actions() -> Iterator[dict[str, Any]]:
            nonlocal total
            for order in iter_mongo_orders():
                if max_docs is not None and total >= max_docs:
                    break
                source = transform_for_es(order)
                total += 1
                yield {
                    "_index": index,
                    "_id": source["order_id"],
                    "_source": source,
                }

        for ok, item in streaming_bulk(
            connection.client,
            actions(),
            chunk_size=settings.bulk_batch_size,
            yield_ok=True,
            raise_on_error=False,
            max_retries=2,
        ):
            if ok:
                succeeded += 1
            else:
                failures += 1
                logger.error("Échec d'indexation : %s", item)
            processed = succeeded + failures
            if processed and processed % (settings.bulk_batch_size * 4) == 0:
                print(f"  Elasticsearch : {processed} documents traités")

    if failures:
        raise RuntimeError(f"{failures} documents n'ont pas été indexés")

    refresh_index(index)
    indexed = document_count(index)
    expected = min(total, mongo_order_count()) if max_docs else mongo_order_count()
    result = {
        "read_from_mongodb": total,
        "successful_bulk_operations": succeeded,
        "failed_bulk_operations": failures,
        "indexed_in_elasticsearch": indexed,
        "expected": expected,
    }
    logger.info("Synchronisation terminée : %s", result)
    if indexed != expected:
        logger.warning("Écart détecté entre MongoDB et Elasticsearch : %s", result)
    return result


def verify_sync() -> dict[str, Any]:
    """Compare MongoDB and Elasticsearch document counts."""
    mongo_count = mongo_order_count()
    es_count = document_count()
    return {"mongodb_orders": mongo_count, "elasticsearch_documents": es_count, "in_sync": mongo_count == es_count}


def main() -> None:
    """CLI entry point: python -m src.etl.mongo_to_elasticsearch."""
    parser = argparse.ArgumentParser(description="Synchroniser MongoDB vers Elasticsearch")
    parser.add_argument("--recreate", action="store_true", help="Recréer l'index avant indexation")
    parser.add_argument("--max-docs", type=int, default=None, help="Limiter le nombre de documents (debug)")
    parser.add_argument("--verify-only", action="store_true", help="Vérifier seulement les compteurs")
    args = parser.parse_args()

    if args.verify_only:
        print(verify_sync())
        return
    result = sync_orders(recreate=args.recreate, max_docs=args.max_docs)
    print("\nRésultat :", result)
    print("Vérification :", verify_sync())


if __name__ == "__main__":
    main()
