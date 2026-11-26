# Phase 2 — Ingestion, nettoyage et modélisation MongoDB

## Résumé

Validation des CSV Olist, nettoyage pandas, construction des 5 collections et
import bulk idempotent dans MongoDB.

## Fichiers créés / modifiés

- `src/ingestion/load_dataset.py`, `src/ingestion/validate_dataset.py`
- `src/etl/cleaning.py`, `src/etl/transformation.py`
- `src/mongodb/connection.py`, `src/mongodb/import_data.py`, `src/mongodb/indexes.py`
- `src/utils/helpers.py` (ajout de `to_mongo`)
- `dataset/processed/validation_report.json` (rapport réel)

## Vérifications

- Avant ajout des CSV : `python -m src.ingestion.validate_dataset` signalait
  explicitement 7 fichiers requis et 2 optionnels manquants.
- Après dépôt des 9 CSV Olist réels dans `dataset/raw/` :
  `validation_report.json` indique `ok: true`, `missing_required: []`,
  `missing_optional: []`.
- Test unitaire synthétique isolé (`tests/test_transformation.py`) → totaux,
  retard, catégories, vendeurs, géo et avis corrects.
- Import MongoDB sur les 9 CSV réels : **99 441 commandes, 99 441 clients,
  32 951 produits, 3 095 vendeurs, 98 410 avis**.
- Deuxième exécution : 0 modification, compteurs identiques (idempotence confirmée).
- Types vérifiés en base : `order_purchase_timestamp` est bien `datetime.datetime` (BSON datetime).
- 18 index MongoDB créés et listés.

## Erreurs corrigées

- `ModuleNotFoundError: No module named 'pymongo'` → dépendances installées.
- `TypeError: NaTType - date` dans les métriques → garde `_is_absent` / `_date`.
- Dates stockées en chaînes → helper `to_mongo()` convertit les `Timestamp` pandas en datetimes Python.
- `RuntimeWarning` sur `__init__` → fichiers réduits à une docstring.

## Erreurs restantes

Aucune. Le dataset Olist réel est présent, validé et importé.
