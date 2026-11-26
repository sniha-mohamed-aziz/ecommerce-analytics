# Explication des requêtes

## MongoDB — 10 requêtes simples

Exécution : `python -m src.mongodb.queries` (`src/mongodb/queries.py`).

| # | Fonction | Intention | Opérateurs clés |
|---|---|---|---|
| 1 | `latest_orders` | 10 dernières commandes | `find`, projection, `sort`, `limit` |
| 2 | `delivered_orders` | Commandes livrées | filtre exact `order_status` |
| 3 | `canceled_orders` | Commandes annulées | filtre exact |
| 4 | `orders_above_amount` | Commandes ≥ seuil | `$gte`, tri descendant |
| 5 | `orders_in_period` | Fenêtre temporelle | `$gte` / `$lte` sur BSON datetime |
| 6 | `orders_for_customer` | Historique d'un client | filtre `customer_id` |
| 7 | `products_in_category` | Produits d'une catégorie | `$regex` insensible à la casse |
| 8 | `low_score_orders` | Avis ≤ 2 | `$lte` sur `review_score` |
| 9 | `orders_by_state` | Commandes par État | `toUpperCase` applicatif + filtre |
| 10 | `projection_pagination` | Projection, tri composé, pagination | `.skip().limit()` |

Variantes mongosh exportées dans `queries/mongodb_simple_queries.js`.

## MongoDB — 10 agrégations avancées

Exécution : `python -m src.mongodb.aggregations` (`src/mongodb/aggregations.py`).

| # | Fonction | Question métier | Étapes notables |
|---|---|---|---|
| 1 | `revenue_by_month` | CA mensuel | `$match`, `$group`, `$dateToString`, `$sort` |
| 2 | `top_categories` | Top catégories en CA | `$unwind`, `$group`, `$limit` |
| 3 | `orders_by_state` | Commandes/CA par État | `$group`, `$addToSet`, `$size` |
| 4 | `average_order_value` | Panier moyen, min, max | `$avg`, `$min`, `$max` |
| 5 | `payment_distribution` | Répartition des paiements | `$unwind`, `$group` |
| 6 | `seller_performance` | Top vendeurs (CA calculé par article, sans double comptage) | `$unwind`, `$addToSet`, `$size`, `$lookup` |
| 7 | `delivery_delay_analysis` | Écarts de livraison par paliers (négatifs = livraison avant la date estimée) | `$addFields`, `$bucket` |
| 8 | `review_distribution` | Distribution des notes | `$group` |
| 9 | `top_customers` | Clients à forte valeur | `$addToSet`, `$size`, `$sort` |
| 10 | `revenue_and_orders_evolution` | Vue multi-facettes | `$facet` (mensuel, statuts, résumé) |

Variantes mongosh exportées dans `queries/mongodb_advanced_queries.js`.

## Elasticsearch — 10 requêtes simples

Fichier : `queries/elasticsearch_simple_queries.json`.

| # | Requête | Intention |
|---|---|---|
| 1 | `match_all` | Toutes les commandes, triées par date |
| 2 | `term` sur `order_status` | Filtre exact sur un keyword |
| 3 | `match` sur `search_text` | Recherche full-text |
| 4 | `range` sur `total_order_value` | Montant ≥ 500 |
| 5 | `exists` sur `review_score` | Commandes notées |
| 6 | `bool` must / must_not / should | Combinaison logique avec `minimum_should_match` |
| 7 | `range` sur date | Période d'achat |
| 8 | `bool.filter` | Filtre non scoré (statut annulé) |
| 9 | `term` sur catégorie | Catégorie `beauty` |
| 10 | `from`/`size` + tri composé | Pagination déterministe |

## Elasticsearch — 10 requêtes avancées

Fichier : `queries/elasticsearch_advanced_queries.json`.

| # | Requête | Intention |
|---|---|---|
| 1 | `date_histogram` + `sum` | CA par mois |
| 2 | `nested` + `terms` | CA par catégorie produit |
| 3 | `terms` sur l'État | Commandes et CA par région |
| 4 | `avg` / `min` / `max` / `cardinality` | Panier moyen et clients uniques |
| 5 | `min` / `max` / `sum` | Période couverte et CA total |
| 6 | `nested` + `terms` | Top produits |
| 7 | `nested` + `reverse_nested` | Top vendeurs avec CA au niveau commande |
| 8 | `nested` sur paiements | Répartition des moyens de paiement |
| 9 | `range` + `date_histogram` | Paliers de retard et tendance mensuelle |
| 10 | `terms` sur `review_score` | Avis, panier moyen et CA par note |

Exécution :

```powershell
python -m src.elasticsearch.queries --validate-only
python -m src.elasticsearch.queries --group simple
python -m src.elasticsearch.queries --group advanced
```

## Pourquoi deux moteurs ?

- **MongoDB** : documents enrichis, agrégations transactionnelles et `$lookup`
  faciles ; idéal pour l'analyse opérationnelle.
- **Elasticsearch** : recherche full-text, filtres rapides et agrégations
  distribuées ; idéal pour les tableaux de bord Kibana.

Les deux vues partent des **mêmes documents** : l'ETL garantit la cohérence.
