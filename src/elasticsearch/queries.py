"""Executable Elasticsearch Query DSL examples (10 simple + 10 advanced)."""

from __future__ import annotations

import argparse
import json
from typing import Any

from src.config.settings import settings
from src.elasticsearch.connection import ElasticsearchClient
from src.utils.helpers import json_preview
from src.utils.logger import get_logger

logger = get_logger(__name__)

QUERY_FILES = {
    "simple": settings.project_root / "queries" / "elasticsearch_simple_queries.json",
    "advanced": settings.project_root / "queries" / "elasticsearch_advanced_queries.json",
}


def load_queries(group: str) -> list[dict[str, Any]]:
    """Load a JSON query file."""
    path = QUERY_FILES[group]
    return json.loads(path.read_text(encoding="utf-8"))


def run_queries(group: str) -> None:
    """Run every query of a group and print a compact result."""
    queries = load_queries(group)
    failures: list[str] = []
    with ElasticsearchClient() as connection:
        assert connection.client is not None
        for item in queries:
            print(f"\n=== {item['name']} ===")
            print(item["description"])
            try:
                response = connection.client.search(index=settings.elasticsearch_index, body=item["body"])
            except Exception as exc:
                logger.error("Requête Elasticsearch échouée (%s) : %s", item["name"], exc)
                print(f"  ERREUR : {exc}")
                failures.append(f"{item['name']} : {exc}")
                continue
            hits = response.get("hits", {})
            total = hits.get("total", {})
            total_value = total.get("value") if isinstance(total, dict) else total
            print(f"  hits: {total_value}")
            for hit in hits.get("hits", [])[:3]:
                print("  -", json_preview(hit.get("_source", {}), 400).replace("\n", " "))
            if "aggregations" in response:
                print("  aggregations:")
                print(json_preview(response["aggregations"], 1400))
    if failures:
        raise RuntimeError(f"{len(failures)} requête(s) Elasticsearch ont échoué : " + "; ".join(failures))


def validate_query_files() -> dict[str, int]:
    """Check the structure of all 20 DSL query examples without contacting ES."""
    counts = {}
    for group, path in QUERY_FILES.items():
        queries = load_queries(group)
        if len(queries) != 10:
            raise ValueError(f"{path.name} doit contenir 10 requêtes, trouvé {len(queries)}")
        for index, item in enumerate(queries, start=1):
            label = f"{path.name}[{index}]"
            for key in ("name", "description", "body"):
                if key not in item:
                    raise ValueError(f"{label} : champ '{key}' manquant")
            body = item["body"]
            if not isinstance(body, dict) or not any(
                key in body for key in ("query", "aggs", "aggregations")
            ):
                raise ValueError(
                    f"{label} : 'body' doit contenir 'query' ou 'aggs'/'aggregations'"
                )
        counts[group] = len(queries)
    return counts


def main() -> None:
    """CLI entry point: python -m src.elasticsearch.queries."""
    parser = argparse.ArgumentParser(description="Exécuter les requêtes Elasticsearch")
    parser.add_argument("--group", choices=("simple", "advanced", "all"), default="all")
    parser.add_argument("--validate-only", action="store_true", help="Valider uniquement les fichiers JSON")
    args = parser.parse_args()

    print("Validation des fichiers :", validate_query_files())
    if args.validate_only:
        return
    for group in (("simple", "advanced") if args.group == "all" else (args.group,)):
        print(f"\n### Requêtes {group} ###")
        run_queries(group)


if __name__ == "__main__":
    main()
