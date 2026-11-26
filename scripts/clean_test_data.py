"""Remove synthetic verification documents without touching the real Olist data.

Usage:
    python scripts/clean_test_data.py
        Delete only the known synthetic fixture identifiers from MongoDB.
        Elasticsearch is left untouched.

    python scripts/clean_test_data.py --confirm-delete-all
        DESTRUCTIVE: delete every MongoDB document and recreate an empty
        Elasticsearch index. Explicit confirmation is required.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.elasticsearch.index_manager import create_index  # noqa: E402
from src.mongodb.connection import MongoDBClient  # noqa: E402

COLLECTIONS = ("orders", "customers", "products", "sellers", "reviews")
SYNTHETIC_IDS = frozenset(
    {
        "O1",
        "O2",
        "C1",
        "C2",
        "P1",
        "P2",
        "S1",
        "S2",
        "R1",
        "order-1",
        "order-2",
        "customer-1",
        "customer-2",
    }
)


def main() -> None:
    """Delete synthetic fixtures, or everything when explicitly confirmed."""
    parser = argparse.ArgumentParser(description="Nettoyage des données de vérification")
    parser.add_argument(
        "--confirm-delete-all",
        action="store_true",
        help="DESTRUCTIF : supprimer toutes les données et recréer un index vide",
    )
    args = parser.parse_args()

    with MongoDBClient() as connection:
        if args.confirm_delete_all:
            counts = {name: connection.db[name].delete_many({}).deleted_count for name in COLLECTIONS}
        else:
            counts = {
                name: connection.db[name]
                .delete_many({"_id": {"$in": sorted(SYNTHETIC_IDS)}})
                .deleted_count
                for name in COLLECTIONS
            }

    if args.confirm_delete_all:
        index = create_index(recreate=True)
        print("DESTRUCTIF : tous les documents MongoDB ont été supprimés :", counts)
        print("Index Elasticsearch vide recréé :", index)
    else:
        print("Documents synthétiques supprimés :", counts)
        print("Elasticsearch laissé intact (utilisez --confirm-delete-all pour tout supprimer).")


if __name__ == "__main__":
    main()
