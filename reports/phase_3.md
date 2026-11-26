# Phase 3 — Requêtes MongoDB

## Résumé

Implémentation de 10 requêtes simples et 10 agrégations avancées sur la
collection `orders` enrichie.

## Fichiers créés / modifiés

- `src/mongodb/queries.py` : 10 requêtes (projection, tri, pagination, filtres, regex, plage de dates).
- `src/mongodb/aggregations.py` : 10 pipelines (`$match`, `$group`, `$unwind`, `$lookup`, `$bucket`, `$facet`, ...).
- `queries/mongodb_simple_queries.js`, `queries/mongodb_advanced_queries.js` : variantes mongosh.

## Vérifications

- `python -m src.mongodb.queries` → 10 requêtes exécutées, aucun message d'erreur.
- `python -m src.mongodb.aggregations` → 10 agrégations exécutées ; `$dateToString` fonctionne après correction du typage des dates.
- Vérification complémentaire sur le dataset Olist réel (99 441 commandes) :
  **0 erreur** sur les 20 requêtes et agrégations.

## Erreurs restantes

Aucune. Les requêtes ont été exécutées sur les 99 441 commandes réelles.
