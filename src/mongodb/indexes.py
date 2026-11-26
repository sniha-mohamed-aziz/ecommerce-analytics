"""MongoDB index definitions and creation script."""

from __future__ import annotations

from pymongo import ASCENDING, DESCENDING, TEXT

from src.mongodb.connection import MongoDBClient
from src.utils.logger import get_logger

logger = get_logger(__name__)

# (index keys, options). Compound keys support the most frequent filtered sorts.
INDEX_SPECS: dict[str, list[tuple[list[tuple[str, int]], dict]]] = {
    "orders": [
        ([("order_purchase_timestamp", DESCENDING)], {"name": "idx_orders_purchase_date"}),
        ([("order_status", ASCENDING)], {"name": "idx_orders_status"}),
        ([("customer_id", ASCENDING)], {"name": "idx_orders_customer"}),
        (
            [("customer_state", ASCENDING), ("order_purchase_timestamp", DESCENDING)],
            {"name": "idx_orders_state_date"},
        ),
        ([("total_order_value", DESCENDING)], {"name": "idx_orders_value"}),
        ([("product_categories", ASCENDING)], {"name": "idx_orders_categories"}),
        ([("review_score", ASCENDING)], {"name": "idx_orders_review_score"}),
        (
            [("order_status", ASCENDING), ("order_purchase_timestamp", DESCENDING)],
            {"name": "idx_orders_status_date"},
        ),
    ],
    "customers": [
        ([("customer_unique_id", ASCENDING)], {"name": "idx_customers_unique"}),
        ([("customer_location.state", ASCENDING)], {"name": "idx_customers_state"}),
        ([("customer_location.city", ASCENDING)], {"name": "idx_customers_city"}),
    ],
    "products": [
        ([("product_category_name_english", ASCENDING)], {"name": "idx_products_category"}),
        ([("product_category_name", ASCENDING)], {"name": "idx_products_category_pt"}),
        ([("product_category_name_english", TEXT)], {"name": "txt_products_category"}),
    ],
    "sellers": [
        ([("seller_state", ASCENDING)], {"name": "idx_sellers_state"}),
        ([("seller_city", ASCENDING)], {"name": "idx_sellers_city"}),
    ],
    "reviews": [
        ([("order_id", ASCENDING)], {"name": "idx_reviews_order"}),
        ([("review_score", ASCENDING)], {"name": "idx_reviews_score"}),
    ],
}


def create_indexes() -> dict[str, list[str]]:
    """Create all declared indexes; existing indexes are left untouched."""
    created: dict[str, list[str]] = {}
    with MongoDBClient() as connection:
        for collection_name, specs in INDEX_SPECS.items():
            collection = connection.db[collection_name]
            created[collection_name] = []
            for keys, options in specs:
                name = collection.create_index(keys, name=options["name"])
                created[collection_name].append(name)
            print(f"{collection_name:<12} {len(created[collection_name])} indexes : {', '.join(created[collection_name])}")
    return created


def list_indexes() -> dict[str, list[str]]:
    """List existing index names for every collection."""
    with MongoDBClient() as connection:
        return {
            name: [index["name"] for index in connection.db[name].list_indexes()]
            for name in INDEX_SPECS
        }


def main() -> None:
    """CLI entry point: python -m src.mongodb.indexes."""
    create_indexes()
    print("\nIndexes présents :")
    for collection, indexes in list_indexes().items():
        print(f"  {collection:<12} {', '.join(indexes)}")


if __name__ == "__main__":
    main()
