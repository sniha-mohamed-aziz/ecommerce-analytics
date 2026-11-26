"""Simple interactive CLI for the NoSQL E-Commerce Analytics Platform.

Usage: python -m src.cli
"""

from __future__ import annotations

import argparse
from typing import Callable

from src.config.settings import settings
from src.elasticsearch.index_manager import document_count
from src.etl.mongo_to_elasticsearch import sync_orders, verify_sync
from src.ingestion.validate_dataset import validate_dataset
from src.mongodb.aggregations import run_all as run_advanced_queries
from src.mongodb.import_data import import_all
from src.mongodb.indexes import create_indexes
from src.mongodb.queries import run_all as run_simple_queries


def validate() -> None:
    """Check CSV presence and headers."""
    result = validate_dataset()
    print(f"Validation : {'OK' if result.ok else 'ECHEC'}")
    if result.missing:
        print("Manquants : " + ", ".join(result.missing))


def import_mongo() -> None:
    """Import all collections into MongoDB."""
    print(import_all())


def create_mongo_indexes() -> None:
    """Create MongoDB indexes."""
    create_indexes()


def to_elasticsearch() -> None:
    """Synchronize MongoDB orders to Elasticsearch."""
    print(sync_orders())


def check_elasticsearch() -> None:
    """Print the Elasticsearch index state and sync status."""
    print(f"Documents dans l'index : {document_count()}")
    print(verify_sync())


def run_es_queries() -> None:
    """Run all Elasticsearch Query DSL examples."""
    from src.elasticsearch.queries import run_queries

    run_queries("simple")
    run_queries("advanced")


def show_config() -> None:
    """Print non-secret configuration values."""
    print(f"MongoDB      : {settings.mongo_host}:{settings.mongo_port}/{settings.mongo_database}")
    print(f"Elasticsearch: {settings.elasticsearch_url}")
    print(f"Kibana       : {settings.kibana_url}")
    print(f"Dataset      : {settings.raw_dataset}")


ACTIONS: dict[str, tuple[str, Callable[[], None]]] = {
    "1": ("Vérifier le dataset", validate),
    "2": ("Importer dans MongoDB", import_mongo),
    "3": ("Créer les indexes MongoDB", create_mongo_indexes),
    "4": ("Requêtes MongoDB simples", run_simple_queries),
    "5": ("Requêtes MongoDB avancées", run_advanced_queries),
    "6": ("Transférer vers Elasticsearch", to_elasticsearch),
    "7": ("Vérifier Elasticsearch", check_elasticsearch),
    "8": ("Requêtes Elasticsearch", run_es_queries),
    "9": ("Afficher la configuration", show_config),
}


def menu() -> None:
    """Display the interactive menu."""
    while True:
        print("\n=== NoSQL E-Commerce Analytics ===")
        for key, (label, _) in ACTIONS.items():
            print(f"  {key}. {label}")
        print("  0. Quitter")
        choice = input("Votre choix : ").strip()
        if choice == "0":
            print("Au revoir")
            return
        action = ACTIONS.get(choice)
        if action is None:
            print("Choix invalide")
            continue
        try:
            action[1]()
        except Exception as exc:  # noqa: BLE001 - CLI must remain usable
            print(f"Erreur : {exc}")


def main() -> None:
    """CLI entry point: python -m src.cli."""
    parser = argparse.ArgumentParser(description="Menu CLI du projet")
    parser.add_argument("--action", choices=ACTIONS, help="Exécuter une action sans menu interactif")
    args = parser.parse_args()
    if args.action:
        ACTIONS[args.action][1]()
        return
    menu()


if __name__ == "__main__":
    main()
