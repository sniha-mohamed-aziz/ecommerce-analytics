"""Access to the explicit Elasticsearch index mapping."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from src.config.settings import settings

MAPPING_PATH = settings.project_root / "elasticsearch" / "mappings" / "ecommerce_orders.json"


def load_index_body(path: Path | None = None) -> dict[str, Any]:
    """Load and return the JSON index settings and mappings."""
    target = path or MAPPING_PATH
    if not target.is_file():
        raise FileNotFoundError(f"Mapping introuvable : {target}")
    return json.loads(target.read_text(encoding="utf-8"))


def expected_fields(path: Path | None = None) -> set[str]:
    """Return the set of root fields declared in the mapping."""
    return set(load_index_body(path)["mappings"]["properties"].keys())


def validate_document(document: dict[str, Any], path: Path | None = None) -> list[str]:
    """Return the root fields of a document that are absent from the mapping."""
    return sorted(set(document.keys()) - expected_fields(path))


def main() -> None:
    """CLI entry point: python -m src.elasticsearch.mappings."""
    body = load_index_body()
    fields = body["mappings"]["properties"]
    print(f"Mapping {MAPPING_PATH.relative_to(settings.project_root)}")
    print(f"Champs racine : {len(fields)}")
    for name, definition in fields.items():
        print(f"  {name:<35} {definition.get('type', 'object')}")


if __name__ == "__main__":
    main()
