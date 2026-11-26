# Phase 4 — Elasticsearch et pipeline ETL

## Résumé

Connexion Elasticsearch, mapping explicite, gestion d'index, synchronisation
idempotente MongoDB → Elasticsearch et orchestration complète.

## Fichiers créés / modifiés

- `src/elasticsearch/connection.py`, `mappings.py`, `index_manager.py`
- `elasticsearch/mappings/ecommerce_orders.json`
- `src/etl/mongo_to_elasticsearch.py`, `src/etl/pipeline.py`

## Vérifications

- Mapping : `dynamic: strict`, `nested` sur `products`/`sellers`/`payment_information`, `geo_point`, dates et montants typés.
- Transformation : validation par liste blanche des champs (`validate_document`).
- Ajout de `product_ids` et `seller_ids` en keyword racine pour les visualisations Kibana Top produits/vendeurs.
- Rapport pipeline réel écrit dans `dataset/processed/pipeline_report.json`.

## Erreurs corrigées

- `KeyError: 'type'` dans `mappings.py` → lecture sûre des propriétés.
- Champs manquants après extension du mapping → `_text(value, default="")` et transformation mise à jour.
- Tests unitaires de transformation → 16 tests au vert.

## Vérification complémentaire (stack démarrée)

Un premier test avec 2 commandes synthétiques a validé la mécanique puis ces
documents ont été supprimés. Le pipeline a ensuite été exécuté sur le vrai
dataset Olist : `dataset/processed/pipeline_report.json` indique
**99 441 documents indexés** et `in_sync: true`. Vérification directe :
`orders = 99 441` dans MongoDB et `count = 99 441` dans Elasticsearch.
Le mapping réel contient bien `nested`, `geo_point`, `product_ids` et
`seller_ids`. Période réelle : `2016-09-04T21:15:19.000Z` →
`2018-10-17T17:30:18.000Z` ; somme de `total_order_value` :
**13 591 643,699916363**.

## Erreurs restantes

Aucune. Le dataset Olist réel est chargé et synchronisé.
