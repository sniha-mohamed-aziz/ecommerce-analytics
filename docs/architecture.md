# Architecture technique

## Vue d'ensemble

```text
CSV Olist (dataset/raw)
        │
        ▼
Python 3.10+  ── validation ──> dataset/processed/validation_report.json
        │
        ├── nettoyage (pandas) ──> rapports de qualité
        │
        ├── transformation ──> 5 collections MongoDB
        │                        (orders enrichie + références)
        ▼
MongoDB 7.0  ── orders ──> ETL idempotent ──> Elasticsearch 8.13.4
   :27017/27018                                   :9200
        │                                           │
        └── indexes ────────────────────────────────┼──> Kibana 8.13.4 :5601
                                                    └──> Data view + dashboard BI
```

Le projet suit un pipeline **CSV → Python → MongoDB → Elasticsearch → Kibana**.
Chaque étape est exécutable seule ou via `src/etl/pipeline.py`.

## Services Docker Compose

| Service | Image | Port hôte | Volume | Rôle |
|---|---|---|---|---|
| `mongodb` | `mongo:7.0` | `${MONGO_PORT:-27017}` → 27017 | `mongodb_data` | Stockage des 5 collections |
| `elasticsearch` | `docker.elastic.co/elasticsearch/elasticsearch:8.13.4` | 9200 | `elasticsearch_data` | Index de recherche et agrégations |
| `kibana` | `docker.elastic.co/kibana/kibana:8.13.4` | 5601 | — | Data view, requêtes sauvegardées, dashboard |

Tous les services partagent le réseau bridge `ecommerce-net`, ont une politique
`restart: unless-stopped` et un healthcheck. Kibana attend que Elasticsearch soit
`healthy` avant de démarrer.

> **Note machine locale :** un `mongod.exe` occupe déjà le port 27017 sur le poste
> de développement. Le fichier `.env` local (non versionné) fixe donc
> `MONGO_PORT=27018`. Compose lit ce même fichier : le conteneur expose 27018.
> Sans `.env`, la configuration par défaut est bien 27017.

## Sécurité (développement uniquement)

- Elasticsearch : `xpack.security.enabled=false`, `discovery.type=single-node`.
- MongoDB : compte racine local `admin` / `admin` via variables d'environnement.
- Aucun secret réel n'est commité ; `.env.example` contient uniquement des valeurs
  de développement et `.env` est ignoré par Git.

**Cette configuration n'est pas destinée à la production.** Pour un déploiement
réel : activer TLS, X-Pack Security, des mots de passe forts, des rôles MongoDB
et limiter l'exposition des ports.

## Couches Python

| Dossier | Responsabilité |
|---|---|
| `src/config/settings.py` | Configuration centralisée (dataclass immuable, `.env`) |
| `src/ingestion/` | Découverte, validation et lecteur des CSV |
| `src/etl/cleaning.py` | Typage, dates, numériques, doublons, rapports |
| `src/etl/transformation.py` | Construction des documents MongoDB et métriques |
| `src/mongodb/` | Connexion, import bulk, indexes, 10 requêtes + 10 agrégations |
| `src/elasticsearch/` | Connexion, mapping strict, gestion d'index, 20 requêtes DSL |
| `src/etl/mongo_to_elasticsearch.py` | Synchronisation idempotente (`_id = order_id`) |
| `src/etl/pipeline.py` | Orchestration et rapport réel d'exécution |
| `src/kibana/setup_dashboard.py` | Génération NDJSON, import et vérification API |
| `src/cli.py` | Menu interactif et action unique (`--action`) |
| `tests/` | 16 tests pytest sur données synthétiques |

## Flux de données détaillé

1. **Validation** : présence des 7 CSV requis et des 2 optionnels, en-têtes,
   nombre de lignes. Écrit `dataset/processed/validation_report.json`.
2. **Nettoyage** : conversion des dates en `datetime`, des montants en `float`,
   suppression des doublons et des lignes invalides, rapports par table.
3. **Transformation** : `orders` embarque les items, paiements et vendeurs de la
   commande (tableaux bornés) et garde des références vers `customers`,
   `products`, `sellers`, `reviews`. Les `_id` sont les identifiants Olist.
4. **Import MongoDB** : `bulk_write` avec `ReplaceOne(..., upsert=True)` →
   réexécutable sans doublon. Les dates restent des **BSON datetime**.
5. **Indexes** : 18 index nommés répartis sur les 5 collections.
6. **Elasticsearch** : mapping explicite `dynamic: strict`, `nested` sur
   `products`, `sellers`, `payment_information`, `geo_point` validé pour le Brésil.
   `_id` Elasticsearch = `order_id` → réindexation sans duplication.
7. **Kibana** : data view `ecommerce-orders-data-view` sur le champ temporel
   `order_purchase_timestamp`, 3 recherches sauvegardées, 12 visualisations
   TSVB (metric/line/bar) et 2 visualisations legacy (pie/table), dashboard
   `E-COMMERCE BUSINESS ANALYTICS` avec 14 panneaux.

## Idempotence

| Étape | Mécanisme |
|---|---|
| Import MongoDB | `ReplaceOne` avec `_id` Olist et `upsert=True` |
| Index MongoDB | `create_index` avec nom stable |
| Elasticsearch | `create_index(recreate=...)` puis `_id = order_id` |
| Dashboard Kibana | import NDJSON avec `overwrite=true`, identifiants fixes |

## Rapports

Les rapports sont écrits dans `dataset/processed/` et `reports/` uniquement.
Aucun rapport ne presente de chiffre d'analyse réel tant que les CSV Olist ne
sont pas présents dans `dataset/raw/`.
