# Phase 6 — Kibana / dashboard BI

## Résumé

Génération programmatique des saved objects Kibana, export NDJSON réel, import
via l'API Saved Objects et vérification API + navigateur du dashboard sur les
**99 441 documents Olist réels** présents dans Elasticsearch.

## Fichiers créés / modifiés

- `src/kibana/setup_dashboard.py` : génération, import, vérification, restauration
  de la période 2016–2021 et paramètres TSVB corrects pour Kibana 8.13.
- `src/kibana/__init__.py`
- `kibana/exports/ecommerce_dashboard.ndjson` : 19 objets.
- `tests/test_elasticsearch.py` : contrôle de la période restaurée.

## Détails techniques TSVB

Les visualisations TSVB ont nécessité trois ajustements précis, validés dans le
code du plugin installé dans le conteneur Kibana 8.13.4 :

- `time_range_mode: entire_time_range` au niveau `params` **et** de chaque série,
  sinon Kibana utilise « Last value » et affiche `0` pour un jeu de données
  historique ;
- les visualisations catégorielles utilisent `type: top_n` avec les champs plats
  `terms_field`, `terms_size`, `terms_order_by` et `terms_direction` sur la série ;
  le tableau `segments` seul est insuffisant pour le moteur TSVB ;
- les références Kibana 8.x utilisent
  `references[].name = "<panelIndex>:panel_<panelIndex>"` et
  `panelsJSON[].panelRefName = "panel_<panelIndex>"`.

## Contenu de l'export

- 1 data view `ecommerce-orders-data-view` (champ temporel `order_purchase_timestamp`) ;
- 3 recherches sauvegardées : `All Orders`, `Delayed Deliveries`, `Low Review Scores` ;
- 12 visualisations TSVB (Total Revenue, Total Orders, Average Order Value,
  Revenue Evolution Over Time, Orders by Status, Revenue by Product Category,
  Orders by Brazilian State, Payment Method Distribution, Delivery Delay
  Analysis, Customer Review Score Distribution, Top 10 Products,
  Monthly Order Trends) ;
- 2 visualisations legacy pour compléter les 5 types de graphiques demandés :
  `Orders by Status (Donut)` (pie) et `Revenue by Category (Table)` (table).
- 1 dashboard `E-COMMERCE BUSINESS ANALYTICS` avec 14 panneaux.

## Vérifications réelles

- `python -m src.kibana.setup_dashboard --export-only` → 17 lignes NDJSON.
- Import API : `successCount: 17`, `success: True`, `warnings: []`.
- Vérification API : `{'id': 'ecommerce-business-analytics',
  'title': 'E-COMMERCE BUSINESS ANALYTICS', 'panels': 12}`.
- Vérification navigateur headless : titre présent, 14 panneaux rendus,
  `embeddablePanelLoadingIndicator = 0`, période `Jan 1, 2016` → `Jan 1, 2021`
  restaurée.
- Valeurs réelles vérifiées dans les réponses `POST /internal/metrics/vis/data` :
  revenu total **13 591 643,699916363**, **99 441** commandes, panier moyen
  **136,68048088732377**.
- Graphiques catégoriels vérifiés avec leurs vrais champs Olist :
  `delivered = 96 478`, `shipped = 1 107`, `SP = 41 746`, `RJ = 12 852`,
  `credit_card = 76 505`, `boleto = 19 784`, `false = 89 941`, `true = 6 535`,
  note `5 = 56 762`, et le produit `99a4788...` = 467 commandes.
- Les deux graphiques temporels contiennent 61 buckets dont 24/25 non nuls ;
  les buckets postérieurs à octobre 2018 sont vides car le dataset réel s'arrête
  le `2018-10-17T17:30:18.000Z`. Ce comportement est attendu.
- `python -m pytest -q` → 16 passed.

## Erreurs restantes

Aucune erreur bloquante. Un avertissement CSP propre à Kibana apparaît dans la
console du navigateur (script inline), sans rapport avec les saved objects.
L'API `/internal/telemetry/last_reported` peut répondre 400 dans cet
environnement local sans sécurité ; cela n'affecte pas les panneaux.

## Nettoyage

Les objets de diagnostic temporaires (`debug-metric-legacy`, `debug-dashboard`
et `UI Reference Dashboard`) ont été supprimés via l'API Saved Objects. Il reste
exactement 14 visualisations et 1 dashboard dans Kibana. Les 2 commandes
synthétiques utilisées lors des premiers tests ETL ont été supprimées de MongoDB
et d'Elasticsearch (`scripts/clean_test_data.py`). Le dashboard reste importé et
vérifiable sur les données réelles.
