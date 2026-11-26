"""Idempotent MongoDB import from the cleaned Olist CSV files."""

from __future__ import annotations

import argparse
from typing import Callable

from pymongo import ReplaceOne
from pymongo.results import BulkWriteResult

from src.config.settings import settings
from src.etl.cleaning import clean_all
from src.etl.transformation import build_all_documents
from src.ingestion.load_dataset import download_instructions, load_raw_dataset
from src.mongodb.connection import MongoDBClient
from src.utils.helpers import to_mongo
from src.utils.logger import get_logger

logger = get_logger(__name__)

COLLECTIONS = ("customers", "products", "sellers", "reviews", "orders")


def import_collection(collection_name: str, documents: list[dict]) -> int:
    """Upsert documents by their Olist _id (safe to run repeatedly)."""
    if not documents:
        logger.warning("Aucun document à importer dans '%s'", collection_name)
        return 0
    with MongoDBClient() as connection:
        collection = connection.db[collection_name]
        operations = [
            ReplaceOne({"_id": document["_id"]}, to_mongo(document), upsert=True)
            for document in documents
        ]
        total = len(operations)
        batch_size = settings.bulk_batch_size
        upserted = 0
        modified = 0
        for start in range(0, total, batch_size):
            batch = operations[start : start + batch_size]
            result: BulkWriteResult = collection.bulk_write(batch, ordered=False)
            upserted += result.upserted_count
            modified += result.modified_count
            print(f"  {collection_name}: {min(start + batch_size, total):>6}/{total} documents")
        logger.info(
            "Collection '%s' : %d opérations, %d créés, %d modifiés, %d inchangés",
            collection_name,
            total,
            upserted,
            modified,
            total - upserted - modified,
        )
        return total


def build_documents() -> tuple[dict[str, list[dict]], dict]:
    """Read and clean CSVs, then build all MongoDB documents."""
    frames = load_raw_dataset()
    cleaned, cleaning_reports = clean_all(frames)
    return build_all_documents(cleaned), cleaning_reports


def import_all(collections: tuple[str, ...] = COLLECTIONS) -> dict[str, int]:
    """Run the full import pipeline and return per-collection counts."""
    documents, reports = build_documents()
    for name, report in reports.items():
        logger.info("Rapport nettoyage %s : %s", name, report.to_dict())

    for name in collections:
        print(f"\nImport de la collection '{name}'...")
        import_collection(name, documents.get(name, []))
    # Report the documents actually stored after the idempotent upserts, not
    # the number of bulk operations attempted.
    return verify_counts(collections)


def verify_counts(collections: tuple[str, ...] = COLLECTIONS) -> dict[str, int]:
    """Count documents currently stored in each collection."""
    with MongoDBClient() as connection:
        return {name: connection.db[name].count_documents({}) for name in collections}


def main() -> None:
    """CLI entry point: python -m src.mongodb.import_data."""
    parser = argparse.ArgumentParser(description="Import Olist CSV data into MongoDB")
    parser.add_argument(
        "--collection",
        choices=("all", *COLLECTIONS),
        default="all",
        help="Collection to import (default: all)",
    )
    args = parser.parse_args()
    try:
        counts = import_all(COLLECTIONS if args.collection == "all" else (args.collection,))
    except FileNotFoundError as exc:
        print(f"\nERREUR : {exc}\n")
        print(download_instructions())
        raise SystemExit(1) from exc
    print("\nVérification MongoDB :")
    for name, count in verify_counts().items():
        print(f"  {name:<12} {count:>7} documents")
    print(f"\nImport terminé : {counts}")


if __name__ == "__main__":
    main()
