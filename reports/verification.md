# Vérification réelle de la stack (24 novembre 2026)

Ce rapport consigne des vérifications techniques **et les valeurs réellement
observées** après chargement du dataset Olist complet. Aucun chiffre métier
n'est inventé : il provient des réponses MongoDB/Elasticsearch/Kibana. Les tests
pytest utilisent des fixtures synthétiques isolées et n'écrivent pas dans la
stack réelle.

## Services Docker

```text
nosql_ecommerce_mongodb        mongo:7.0               healthy  27018->27017
nosql_ecommerce_elasticsearch  elasticsearch:8.13.4    healthy  9200
nosql_ecommerce_kibana         kibana:8.13.4           healthy  5601
```

Elasticsearch répond en version **8.13.4** (`cluster_name: docker-cluster`).
Le port local 27017 reste occupé par un `mongod.exe` utilisateur non modifié ;
la stack utilise donc `MONGO_PORT=27018`.

## Dataset Olist

- 9 CSV présents et validés dans `dataset/raw/` : `validation_report.json` indique
  `ok: true`, `missing_required: []`, `missing_optional: []`.
- Pipeline complet exécuté : `dataset/processed/pipeline_report.json`.

## MongoDB

- Connexion et ping OK via PyMongo.
- 18 index créés sur 5 collections.
- Comptages réels : `orders = 99 441`, `customers = 99 441`,
  `products = 32 951`, `sellers = 3 095`, `reviews = 98 410`.
- Deuxième import idempotent : aucun document modifié.
- `order_purchase_timestamp` est un **BSON datetime**.
- 10 requêtes simples et 10 agrégations exécutées : **0 erreur**.

## Elasticsearch

- Index `ecommerce_orders` créé depuis le mapping strict, avec `nested`,
  `geo_point`, `product_ids` et `seller_ids`.
- Synchronisation réelle : **99 441 documents indexés**, `in_sync: true`.
- Mapping strict confirmé par API : `dynamic: strict` et
  `products.properties.seller_id.type = keyword`.
- Période réelle des commandes : `2016-09-04T21:15:19.000Z` →
  `2018-10-17T17:30:18.000Z`.
- Somme de `total_order_value` : **13 591 643,699916363**.
- 20 requêtes DSL exécutées (`--group all`) : **0 erreur**, 20 blocs `=== ... ===`.

## Kibana

- Import Saved Objects : `successCount: 19`, `success: True`, `warnings: []`.
- Vérification API : `{'id': 'ecommerce-business-analytics',
  'title': 'E-COMMERCE BUSINESS ANALYTICS', 'panels': 14}`.
- Après nettoyage des objets de diagnostic : **14 visualisations et 1 dashboard**
  dans Kibana.
- Vérification navigateur (headless) : titre présent, **14 panneaux rendus**,
  `embeddablePanelLoadingIndicator = 0`, période restaurée du 1er janvier 2016
  au 1er janvier 2021.
- Valeurs réellement rendues : revenu total **13 591 643,7**, commandes
  **99 441**, panier moyen **136,68**.
- Valeurs catégorielles réellement rendues : `delivered = 96 478`,
  `SP = 41 746`, `credit_card = 76 505`, note `5 = 56 762`, etc.
- Les graphiques temporels ont 61 buckets dont 24 non nuls pour le CA et 25 pour
  les commandes ; les buckets après octobre 2018 sont vides car le dataset réel
  s'arrête à cette date.
- Seuls avertissements observés : politique CSP concernant un script inline de
  Kibana lui-même et un 400 sur `/internal/telemetry/last_reported`, sans lien
  avec les saved objects ni les panneaux.

## Tests

`python -m pytest -q` → **16 passed**.
`python -m compileall -q src tests scripts` → **OK**.

## Nettoyage

Les objets de diagnostic temporaires (`debug-metric-legacy`, `debug-dashboard`,
`UI Reference Dashboard`) ont été supprimés via l'API Saved Objects. Les 2
documents synthétiques utilisés lors des premiers tests ETL ont été supprimés de
MongoDB et d'Elasticsearch (`scripts/clean_test_data.py`). Le dashboard reste
importé et vérifiable sur les 99 441 documents réels.

## Audit final

Voir `reports/audit_final.md` pour le détail des corrections apportées après cet
audit : gestion des codes de sortie, CA vendeurs sans double comptage, mapping
`seller_id`, valeurs réelles des requêtes de démonstration et script PowerShell
tout-en-un vérifié.
