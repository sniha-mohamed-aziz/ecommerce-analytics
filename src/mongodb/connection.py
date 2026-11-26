"""MongoDB connection helper."""

from __future__ import annotations

from typing import Iterator

from pymongo import MongoClient
from pymongo.database import Database

from src.config.settings import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)


class MongoDBClient:
    """Context-managed MongoDB client with a short server selection timeout."""

    def __init__(self, uri: str | None = None, database_name: str | None = None) -> None:
        self.uri = uri or settings.mongo_uri
        self.database_name = database_name or settings.mongo_database
        self.client: MongoClient | None = None

    def __enter__(self) -> "MongoDBClient":
        self.client = MongoClient(self.uri, serverSelectionTimeoutMS=5000)
        self.client.admin.command("ping")
        logger.info("Connecté à MongoDB (%s) - base '%s'", settings.mongo_host, self.database_name)
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        if self.client is not None:
            self.client.close()
            logger.info("Connexion MongoDB fermée")

    @property
    def db(self) -> Database:
        """Return the configured database."""
        if self.client is None:
            raise RuntimeError("Utiliser MongoDBClient comme context manager")
        return self.client[self.database_name]

    def database(self) -> Database:
        """Return the configured database (explicit method form)."""
        return self.db


def get_database() -> Iterator[Database]:
    """Yield a database from a managed connection (useful for scripts)."""
    with MongoDBClient() as connection:
        yield connection.db


def main() -> None:
    """CLI entry point: python -m src.mongodb.connection."""
    with MongoDBClient() as connection:
        print(f"MongoDB OK | base : {connection.database_name}")
        print("Collections : " + ", ".join(sorted(connection.db.list_collection_names())))


if __name__ == "__main__":
    main()
