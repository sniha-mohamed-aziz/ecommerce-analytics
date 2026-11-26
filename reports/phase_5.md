# Phase 5 — Requêtes Elasticsearch DSL

## Résumé

20 requêtes Elasticsearch au format JSON, exécutables via un module Python
réutilisable.

## Fichiers créés / modifiés

- `queries/elasticsearch_simple_queries.json` : 10 requêtes simples.
- `queries/elasticsearch_advanced_queries.json` : 10 requêtes avancées.
- `src/elasticsearch/queries.py` : chargeur, exécuteur et validateur.

## Vérifications

- `python -m src.elasticsearch.queries --validate-only` → `{'simple': 10, 'advanced': 10}`.
- Validation JSON standalone → OK.
- Test pytest `test_query_files_contain_twenty_valid_queries` → OK.

## Vérification complémentaire (stack démarrée)

`python -m src.elasticsearch.queries --group all` → 20 requêtes exécutées contre
Elasticsearch 8.13.4, **0 erreur**, 20 blocs de résultats. Un premier passage
avec 2 commandes synthétiques a validé l'exécuteur ; les données synthétiques ont
ensuite été supprimées. Les requêtes ont été rejouées sur les **99 441 documents
Olist réels** sans erreur.

## Erreurs restantes

Aucune. Les 20 requêtes DSL sont exécutables sur le dataset réel chargé.
