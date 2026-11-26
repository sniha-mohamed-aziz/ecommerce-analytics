"""Elasticsearch connection helper."""

from __future__ import annotations

from elasticsearch import Elasticsearch

from src.config.settings import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)


class ElasticsearchClient:
    """Context-managed Elasticsearch client for the local Docker stack."""

    def __init__(self, url: str | None = None) -> None:
        self.url = url or settings.elasticsearch_url
        self.client: Elasticsearch | None = None

    def __enter__(self) -> "ElasticsearchClient":
        self.client = Elasticsearch(self.url, request_timeout=30, verify_certs=False)
        if not self.client.ping():
            raise ConnectionError(f"Elasticsearch injoignable : {self.url}")
        info = self.client.info()
        logger.info(
            "Connecté à Elasticsearch %s (%s)",
            info["version"]["number"],
            self.url,
        )
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        if self.client is not None:
            self.client.close()


def main() -> None:
    """CLI entry point: python -m src.elasticsearch.connection."""
    with ElasticsearchClient() as connection:
        assert connection.client is not None
        print("Elasticsearch OK | cluster :", connection.client.info()["cluster_name"])


if __name__ == "__main__":
    main()
