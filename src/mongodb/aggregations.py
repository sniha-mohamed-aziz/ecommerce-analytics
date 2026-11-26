"""Ten advanced MongoDB aggregation pipelines for e-commerce analytics."""

from __future__ import annotations

from typing import Any, Callable

from pymongo import DESCENDING

from src.mongodb.connection import MongoDBClient
from src.utils.helpers import print_table, to_builtin
from src.utils.logger import get_logger

logger = get_logger(__name__)


def _aggregate(collection: str, pipeline: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Run an aggregation pipeline and return Python-native documents."""
    with MongoDBClient() as connection:
        return [to_builtin(row) for row in connection.db[collection].aggregate(pipeline)]


def revenue_by_month() -> list[dict[str, Any]]:
    """1. Monthly revenue using $match, $group, $dateToString and $sort."""
    return _aggregate(
        "orders",
        [
            {"$match": {"order_status": "delivered"}},
            {"$group": {
                "_id": {"$dateToString": {"format": "%Y-%m", "date": "$order_purchase_timestamp"}},
                "revenue": {"$sum": "$total_order_value"},
                "orders": {"$sum": 1},
            }},
            {"$project": {"_id": 0, "month": "$_id", "revenue": {"$round": ["$revenue", 2]}, "orders": 1}},
            {"$sort": {"month": 1}},
        ],
    )


def top_categories(limit: int = 10) -> list[dict[str, Any]]:
    """2. Top product categories by revenue (with $unwind)."""
    return _aggregate(
        "orders",
        [
            {"$match": {"order_status": "delivered"}},
            {"$unwind": "$products"},
            {"$group": {
                "_id": "$products.product_category",
                "revenue": {"$sum": "$products.price"},
                "items_sold": {"$sum": 1},
            }},
            {"$project": {"_id": 0, "category": "$_id", "revenue": {"$round": ["$revenue", 2]}, "items_sold": 1}},
            {"$sort": {"revenue": DESCENDING}},
            {"$limit": limit},
        ],
    )


def orders_by_state() -> list[dict[str, Any]]:
    """3. Number of orders and revenue per Brazilian state."""
    return _aggregate(
        "orders",
        [
            {"$match": {"customer_state": {"$nin": ["", None]}}},
            {"$group": {
                "_id": "$customer_state",
                "orders": {"$sum": 1},
                "revenue": {"$sum": "$total_order_value"},
                "customers": {"$addToSet": "$customer_id"},
            }},
            {"$project": {
                "_id": 0,
                "state": "$_id",
                "orders": 1,
                "revenue": {"$round": ["$revenue", 2]},
                "customers": {"$size": "$customers"},
            }},
            {"$sort": {"orders": DESCENDING}},
        ],
    )


def average_order_value() -> list[dict[str, Any]]:
    """4. Average order value (AOV), globally and for delivered orders."""
    return _aggregate(
        "orders",
        [
            {"$group": {
                "_id": None,
                "avg_order_value": {"$avg": "$total_order_value"},
                "min_order_value": {"$min": "$total_order_value"},
                "max_order_value": {"$max": "$total_order_value"},
                "orders": {"$sum": 1},
            }},
            {"$project": {
                "_id": 0,
                "avg_order_value": {"$round": ["$avg_order_value", 2]},
                "min_order_value": {"$round": ["$min_order_value", 2]},
                "max_order_value": {"$round": ["$max_order_value", 2]},
                "orders": 1,
            }},
        ],
    )


def payment_distribution() -> list[dict[str, Any]]:
    """5. Distribution of payment methods."""
    return _aggregate(
        "orders",
        [
            {"$unwind": "$payment_information"},
            {"$group": {
                "_id": "$payment_information.payment_type",
                "payments": {"$sum": 1},
                "total_value": {"$sum": "$payment_information.payment_value"},
            }},
            {"$project": {"_id": 0, "payment_type": "$_id", "payments": 1, "total_value": {"$round": ["$total_value", 2]}}},
            {"$sort": {"payments": DESCENDING}},
        ],
    )


def seller_performance(limit: int = 10) -> list[dict[str, Any]]:
    """6. Top sellers by item revenue, joining reference data with $lookup.

    Revenue is computed from each order item's price. Summing the whole order
    value after unwinding ``sellers`` would double-count orders handled by more
    than one seller.
    """
    return _aggregate(
        "orders",
        [
            {"$match": {"order_status": "delivered"}},
            {"$unwind": "$products"},
            {"$group": {
                "_id": "$products.seller_id",
                "revenue": {"$sum": "$products.price"},
                "order_ids": {"$addToSet": "$order_id"},
            }},
            {"$addFields": {"orders": {"$size": "$order_ids"}}},
            {"$lookup": {
                "from": "sellers",
                "localField": "_id",
                "foreignField": "seller_id",
                "as": "seller_info",
            }},
            {"$unwind": {"path": "$seller_info", "preserveNullAndEmptyArrays": True}},
            {"$addFields": {
                "seller_state": "$seller_info.seller_state",
                "seller_city": "$seller_info.seller_city",
            }},
            {"$project": {"_id": 0, "seller_id": "$_id", "seller_state": 1, "seller_city": 1, "orders": 1, "revenue": {"$round": ["$revenue", 2]}}},
            {"$sort": {"revenue": DESCENDING}},
            {"$limit": limit},
        ],
    )


def delivery_delay_analysis() -> list[dict[str, Any]]:
    """7. Delivery delay buckets using $bucket and $addFields."""
    return _aggregate(
        "orders",
        [
            {"$match": {"delivery_delay_days": {"$ne": None}}},
            {"$addFields": {"delay_bucket_value": {"$ifNull": ["$delivery_delay_days", 0]}}},
            {"$bucket": {
                "groupBy": "$delay_bucket_value",
                # Cover the negative values present in Olist (delivery before
                # the estimated date) instead of sending them to the default
                # bucket, which was incorrectly labelled "90+ days".
                "boundaries": [-10000, -100, -8, -1, 0, 3, 7, 15, 31, 90, 10000],
                "default": "90+ days",
                "output": {
                    "orders": {"$sum": 1},
                    "avg_delay_days": {"$avg": "$delay_bucket_value"},
                },
            }},
            {"$project": {
                "_id": 0,
                "delay_range": {"$switch": {
                    "branches": [
                        {"case": {"$eq": ["$_id", -10000]}, "then": "< -100 days"},
                        {"case": {"$eq": ["$_id", -100]}, "then": "-100 to -9 days"},
                        {"case": {"$eq": ["$_id", -8]}, "then": "-8 to -2 days"},
                        {"case": {"$eq": ["$_id", -1]}, "then": "-1 day"},
                        {"case": {"$eq": ["$_id", 0]}, "then": "0 to 2 days"},
                        {"case": {"$eq": ["$_id", 3]}, "then": "3 to 6 days"},
                        {"case": {"$eq": ["$_id", 7]}, "then": "7 to 14 days"},
                        {"case": {"$eq": ["$_id", 15]}, "then": "15 to 30 days"},
                        {"case": {"$eq": ["$_id", 31]}, "then": "31 to 89 days"},
                        {"case": {"$in": ["$_id", [90, 10000, "90+ days"]]}, "then": "90+ days"},
                    ],
                    "default": "90+ days",
                }},
                "orders": 1,
                "avg_delay_days": {"$round": ["$avg_delay_days", 2]},
            }},
            {"$sort": {"orders": DESCENDING}},
        ],
    )


def review_distribution() -> list[dict[str, Any]]:
    """8. Distribution of customer review scores."""
    return _aggregate(
        "orders",
        [
            {"$match": {"review_score": {"$ne": None}}},
            {"$group": {"_id": "$review_score", "reviews": {"$sum": 1}}},
            {"$project": {"_id": 0, "score": "$_id", "reviews": 1}},
            {"$sort": {"score": 1}},
        ],
    )


def top_customers(limit: int = 10) -> list[dict[str, Any]]:
    """9. Most valuable customers by lifetime revenue."""
    return _aggregate(
        "orders",
        [
            {"$match": {"order_status": "delivered"}},
            {"$group": {
                "_id": "$customer_unique_id",
                "orders": {"$sum": 1},
                "lifetime_value": {"$sum": "$total_order_value"},
                "states": {"$addToSet": "$customer_state"},
            }},
            {"$addFields": {"states_count": {"$size": "$states"}}},
            {"$project": {"_id": 0, "customer_unique_id": "$_id", "orders": 1, "states_count": 1, "lifetime_value": {"$round": ["$lifetime_value", 2]}}},
            {"$sort": {"lifetime_value": DESCENDING}},
            {"$limit": limit},
        ],
    )


def revenue_and_orders_evolution() -> list[dict[str, Any]]:
    """10. Multi-facet monthly revenue, status breakdown and AOV."""
    return _aggregate(
        "orders",
        [
            {"$facet": {
                "monthly": [
                    {"$group": {
                        "_id": {"$dateToString": {"format": "%Y-%m", "date": "$order_purchase_timestamp"}},
                        "revenue": {"$sum": "$total_order_value"},
                        "orders": {"$sum": 1},
                    }},
                    {"$project": {"_id": 0, "month": "$_id", "revenue": {"$round": ["$revenue", 2]}, "orders": 1}},
                    {"$sort": {"month": 1}},
                ],
                "by_status": [
                    {"$group": {"_id": "$order_status", "orders": {"$sum": 1}}},
                    {"$project": {"_id": 0, "status": "$_id", "orders": 1}},
                    {"$sort": {"orders": DESCENDING}},
                ],
                "summary": [
                    {"$group": {"_id": None, "avg_order_value": {"$avg": "$total_order_value"}, "total_orders": {"$sum": 1}}},
                    {"$project": {"_id": 0, "avg_order_value": {"$round": ["$avg_order_value", 2]}, "total_orders": 1}},
                ],
            }}
        ],
    )


ADVANCED_QUERIES: tuple[tuple[str, Callable[[], list[dict[str, Any]]]], ...] = (
    ("1. Chiffre d'affaires par mois", revenue_by_month),
    ("2. Top 10 catégories", top_categories),
    ("3. Commandes par état", orders_by_state),
    ("4. Panier moyen", average_order_value),
    ("5. Moyens de paiement", payment_distribution),
    ("6. Performance des vendeurs", seller_performance),
    ("7. Retards de livraison", delivery_delay_analysis),
    ("8. Distribution des avis", review_distribution),
    ("9. Clients les plus importants", top_customers),
    ("10. Évolution CA et commandes ($facet)", revenue_and_orders_evolution),
)


def run_all() -> None:
    """Run and display the ten advanced aggregations; fail if any fails."""
    failures: list[str] = []
    for title, query in ADVANCED_QUERIES:
        try:
            rows = query()
        except Exception as exc:
            logger.error("Aggregation '%s' échouée : %s", title, exc)
            failures.append(f"{title} : {exc}")
            rows = [{"erreur": str(exc)}]
        if rows and isinstance(rows[0], dict) and "monthly" in rows[0]:
            facet = rows[0]
            print(f"\n=== {title} ===")
            print("  monthly   :", facet["monthly"][:5])
            print("  by_status :", facet["by_status"][:5])
            print("  summary   :", facet["summary"][:1])
        else:
            print_table(rows[:10], title)
    if failures:
        raise RuntimeError(f"{len(failures)} agrégation(s) ont échoué : " + "; ".join(failures))


def main() -> None:
    """CLI entry point: python -m src.mongodb.aggregations."""
    print("Aggregations MongoDB avancées (10)")
    try:
        run_all()
    except RuntimeError as exc:
        raise SystemExit(f"ERREUR : {exc}") from exc


if __name__ == "__main__":
    main()
