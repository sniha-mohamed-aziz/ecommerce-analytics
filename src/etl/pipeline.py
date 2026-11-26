"""End-to-end orchestration of the Olist analytics pipeline."""

from __future__ import annotations

import argparse
import json
from typing import Any

from src.config.settings import settings
from src.etl.mongo_to_elasticsearch import sync_orders, verify_sync
from src.ingestion.validate_dataset import validate_dataset
from src.mongodb.import_data import import_all
from src.mongodb.indexes import create_indexes
from src.utils.helpers import ensure_parent_dir
from src.utils.logger import get_logger

logger = get_logger(__name__)

STEPS = ("validate", "mongo", "indexes", "elasticsearch")


def run_pipeline(steps: tuple[str, ...] = STEPS, recreate_index: bool = False) -> dict[str, Any]:
    """Run selected pipeline steps and write a factual execution report."""
    report: dict[str, Any] = {"steps": list(steps)}
    if "validate" in steps:
        validation = validate_dataset()
        report["validation"] = validation.to_dict()
        if not validation.ok:
            logger.error("Validation du dataset échouée, pipeline interrompu")
            _write_report(report)
            return report

    if "mongo" in steps:
        report["mongodb_import"] = import_all()

    if "indexes" in steps:
        report["mongodb_indexes"] = create_indexes()

    if "elasticsearch" in steps:
        report["elasticsearch_sync"] = sync_orders(recreate=recreate_index)
        report["verification"] = verify_sync()

    _write_report(report)
    return report


def _write_report(report: dict[str, Any]) -> None:
    """Persist the execution report (never inside dataset/raw)."""
    path = ensure_parent_dir(settings.processed_dataset / "pipeline_report.json")
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    logger.info("Rapport d'exécution : %s", path)


def main() -> None:
    """CLI entry point: python -m src.etl.pipeline."""
    parser = argparse.ArgumentParser(description="Pipeline complet CSV -> MongoDB -> Elasticsearch")
    parser.add_argument("--step", choices=(*STEPS, "all"), default="all")
    parser.add_argument("--recreate-index", action="store_true", help="Recréer l'index Elasticsearch")
    args = parser.parse_args()
    steps = STEPS if args.step == "all" else (args.step,)
    report = run_pipeline(steps, recreate_index=args.recreate_index)
    print("\nRapport pipeline :")
    print(json.dumps(report, ensure_ascii=False, indent=2, default=str)[:3000])
    if "validation" in report and not report["validation"].get("ok", False):
        raise SystemExit("Validation du dataset échouée : aucun résultat d'analyse n'a été produit")


if __name__ == "__main__":
    main()
