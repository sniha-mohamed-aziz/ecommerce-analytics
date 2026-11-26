"""Create, verify and optionally recreate the ecommerce_orders index."""

from __future__ import annotations

import argparse

from elasticsearch import NotFoundError

from src.config.settings import settings
from src.elasticsearch.connection import ElasticsearchClient
from src.elasticsearch.mappings import load_index_body
from src.utils.logger import get_logger

logger = get_logger(__name__)


def index_exists(index: str | None = None) -> bool:
    """Return True when the target index exists."""
    target = index or settings.elasticsearch_index
    with ElasticsearchClient() as connection:
        assert connection.client is not None
        return bool(connection.client.indices.exists(index=target))


def create_index(index: str | None = None, recreate: bool = False) -> str:
    """Create the index from the explicit mapping.

    Args:
        index: Index name (defaults to settings.elasticsearch_index).
        recreate: Delete the existing index first. This is destructive and must
            only be requested explicitly by the user.
    """
    target = index or settings.elasticsearch_index
    body = load_index_body()
    with ElasticsearchClient() as connection:
        assert connection.client is not None
        exists = bool(connection.client.indices.exists(index=target))
        if exists and recreate:
            logger.warning("Suppression de l'index '%s' demandée explicitement", target)
            connection.client.indices.delete(index=target)
            exists = False
        if not exists:
            connection.client.indices.create(index=target, body=body)
            logger.info("Index '%s' créé", target)
        else:
            logger.info("Index '%s' déjà présent", target)
    return target


def delete_index(index: str | None = None) -> None:
    """Delete the index (explicit action only)."""
    target = index or settings.elasticsearch_index
    with ElasticsearchClient() as connection:
        assert connection.client is not None
        connection.client.indices.delete(index=target, ignore_unavailable=True)
        logger.warning("Index '%s' supprimé", target)


def refresh_index(index: str | None = None) -> None:
    """Refresh the index so newly indexed documents are searchable."""
    target = index or settings.elasticsearch_index
    with ElasticsearchClient() as connection:
        assert connection.client is not None
        connection.client.indices.refresh(index=target)


def document_count(index: str | None = None) -> int:
    """Return the number of documents in the index (0 when absent)."""
    target = index or settings.elasticsearch_index
    with ElasticsearchClient() as connection:
        assert connection.client is not None
        try:
            response = connection.client.count(index=target)
        except NotFoundError:
            return 0
        return int(response["count"])


def get_mapping(index: str | None = None) -> dict:
    """Return the live mapping of the index."""
    target = index or settings.elasticsearch_index
    with ElasticsearchClient() as connection:
        assert connection.client is not None
        return dict(connection.client.indices.get_mapping(index=target)[target]["mappings"])


def main() -> None:
    """CLI entry point: python -m src.elasticsearch.index_manager."""
    parser = argparse.ArgumentParser(description="Gérer l'index Elasticsearch ecommerce_orders")
    parser.add_argument("--recreate", action="store_true", help="Supprimer puis recréer l'index")
    parser.add_argument("--delete", action="store_true", help="Supprimer l'index")
    parser.add_argument("--mapping", action="store_true", help="Afficher le mapping réel")
    args = parser.parse_args()

    if args.delete:
        delete_index()
        print("Index supprimé")
        return
    target = create_index(recreate=args.recreate)
    print(f"Index : {target}")
    print(f"Documents : {document_count(target)}")
    if args.mapping:
        import json

        print(json.dumps(get_mapping(target), ensure_ascii=False, indent=2)[:2000])


if __name__ == "__main__":
    main()
