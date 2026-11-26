"""Ten simple MongoDB queries on the enriched orders collection."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pymongo import DESCENDING

from src.mongodb.connection import MongoDBClient
from src.utils.helpers import print_table, to_builtin
from src.utils.logger import get_logger

logger = get_logger(__name__)

ORDER_PROJECTION = {
    "order_id": 1,
    "customer_id": 1,
    "order_status": 1,
    "order_purchase_timestamp": 1,
    "total_order_value": 1,
    "customer_state": 1,
    "_id": 0,
}


def latest_orders(limit: int = 10) -> list[dict[str, Any]]:
    """1. Ten most recent orders (projection, sort and pagination)."""
    with MongoDBClient() as connection:
        return list(connection.db.orders.find({}, ORDER_PROJECTION).sort("order_purchase_timestamp", DESCENDING).limit(limit))


def delivered_orders(limit: int = 10) -> list[dict[str, Any]]:
    """2. Delivered orders."""
    with MongoDBClient() as connection:
        return list(connection.db.orders.find({"order_status": "delivered"}, ORDER_PROJECTION).sort("order_purchase_timestamp", DESCENDING).limit(limit))


def canceled_orders(limit: int = 10) -> list[dict[str, Any]]:
    """3. Canceled orders."""
    with MongoDBClient() as connection:
        return list(connection.db.orders.find({"order_status": "canceled"}, ORDER_PROJECTION).sort("order_purchase_timestamp", DESCENDING).limit(limit))


def orders_above_amount(min_amount: float, limit: int = 10) -> list[dict[str, Any]]:
    """4. Orders whose total value exceeds a threshold."""
    with MongoDBClient() as connection:
        return list(connection.db.orders.find({"total_order_value": {"$gte": min_amount}}, ORDER_PROJECTION).sort("total_order_value", DESCENDING).limit(limit))


def orders_in_period(start: datetime, end: datetime, limit: int = 10) -> list[dict[str, Any]]:
    """5. Orders purchased inside an inclusive date range."""
    with MongoDBClient() as connection:
        return list(connection.db.orders.find({"order_purchase_timestamp": {"$gte": start, "$lte": end}}, ORDER_PROJECTION).sort("order_purchase_timestamp", DESCENDING).limit(limit))


def orders_for_customer(customer_id: str, limit: int = 10) -> list[dict[str, Any]]:
    """6. All orders of one customer."""
    with MongoDBClient() as connection:
        return list(connection.db.orders.find({"customer_id": customer_id}, ORDER_PROJECTION).sort("order_purchase_timestamp", DESCENDING).limit(limit))


def products_in_category(category: str, limit: int = 10) -> list[dict[str, Any]]:
    """7. Products belonging to a translated category."""
    with MongoDBClient() as connection:
        return list(
            connection.db.products.find(
                {"product_category_name_english": {"$regex": f"^{category}$", "$options": "i"}},
                {"_id": 0, "product_id": 1, "product_category_name_english": 1},
            ).limit(limit)
        )


def example_customer_id() -> str:
    """Return a customer identifier that really exists in MongoDB."""
    with MongoDBClient() as connection:
        row = connection.db.orders.find_one({}, {"customer_id": 1, "_id": 0})
    return str(row["customer_id"]) if row and row.get("customer_id") else ""


def example_category() -> str:
    """Return a translated category that really exists in MongoDB."""
    with MongoDBClient() as connection:
        row = connection.db.products.find_one(
            {"product_category_name_english": {"$nin": [None, ""]}},
            {"product_category_name_english": 1, "_id": 0},
        )
    return str(row["product_category_name_english"]) if row else ""


def low_score_orders(max_score: int = 2, limit: int = 10) -> list[dict[str, Any]]:
    """8. Orders with a low customer review score."""
    with MongoDBClient() as connection:
        return list(
            connection.db.orders.find(
                {"review_score": {"$lte": max_score}},
                {**ORDER_PROJECTION, "review_score": 1},
            ).sort("review_score", 1).limit(limit)
        )


def orders_by_state(state: str, limit: int = 10) -> list[dict[str, Any]]:
    """9. Orders shipped to one Brazilian state."""
    with MongoDBClient() as connection:
        return list(connection.db.orders.find({"customer_state": state.upper()}, ORDER_PROJECTION).sort("order_purchase_timestamp", DESCENDING).limit(limit))


def projection_pagination(skip: int = 0, limit: int = 10) -> list[dict[str, Any]]:
    """10. Explicit projection, sort and pagination example."""
    with MongoDBClient() as connection:
        return list(
            connection.db.orders.find(
                {"order_status": "delivered"},
                {"_id": 0, "order_id": 1, "total_order_value": 1, "review_score": 1},
            ).sort([("total_order_value", DESCENDING), ("order_id", 1)]).skip(skip).limit(limit)
        )


SIMPLE_QUERIES = (
    ("1. Dernières commandes", lambda: latest_orders(5)),
    ("2. Commandes livrées", lambda: delivered_orders(5)),
    ("3. Commandes annulées", lambda: canceled_orders(5)),
    ("4. Commandes > 500 BRL", lambda: orders_above_amount(500, 5)),
    (
        "5. Commandes sur une période",
        lambda: orders_in_period(datetime(2018, 1, 1), datetime(2018, 3, 31, 23, 59, 59), 5),
    ),
    ("6. Commandes d'un client", lambda: orders_for_customer(example_customer_id(), 5)),
    ("7. Produits d'une catégorie", lambda: products_in_category(example_category(), 5)),
    ("8. Avis avec note <= 2", lambda: low_score_orders(2, 5)),
    ("9. Commandes en SP", lambda: orders_by_state("SP", 5)),
    ("10. Projection, tri et pagination", lambda: projection_pagination(0, 5)),
)


def run_all() -> None:
    """Run and display the ten simple queries; fail if any query fails."""
    failures: list[str] = []
    for title, query in SIMPLE_QUERIES:
        try:
            rows = [to_builtin(row) for row in query()]
        except Exception as exc:
            logger.error("Requête '%s' échouée : %s", title, exc)
            failures.append(f"{title} : {exc}")
            rows = [{"erreur": str(exc)}]
        print_table(rows[:5], title)
    if failures:
        raise RuntimeError(f"{len(failures)} requête(s) MongoDB ont échoué : " + "; ".join(failures))


def main() -> None:
    """CLI entry point: python -m src.mongodb.queries."""
    print("Requêtes MongoDB simples (10)")
    try:
        run_all()
    except RuntimeError as exc:
        raise SystemExit(f"ERREUR : {exc}") from exc


if __name__ == "__main__":
    main()
