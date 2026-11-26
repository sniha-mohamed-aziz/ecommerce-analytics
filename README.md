# NoSQL E-Commerce Analytics Platform

Plateforme d'analytics e-commerce reproductible construite sur le dataset
[Olist Brazilian E-Commerce](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) :
**CSV → Python ETL → MongoDB 7 → Elasticsearch 8.13 → Kibana 8.13**.

Le projet fournit :

- 5 collections MongoDB dont une collection `orders` enrichie ;
- 18 indexes MongoDB ;
- **10 requêtes simples + 10 agrégations avancées MongoDB** ;
- un mapping Elasticsearch strict avec champs `nested` et `geo_point` ;
- **10 requêtes simples + 10 requêtes avancées Elasticsearch DSL** ;
- un dashboard Kibana **« E-COMMERCE BUSINESS ANALYTICS »** avec 14 visualisations et 5 types de graphiques ;
- un pipeline CSV→MongoDB→Elasticsearch idempotent ;
- 16 tests pytest automatisés ;
- une documentation complète et un guide de soutenance de 10 minutes.

> **Données réelles chargées.** Les 9 CSV Olist sont présents dans `dataset/raw/`
> et le pipeline a importé **99 441 commandes** dans MongoDB puis synchronisé
> **99 441 documents** dans Elasticsearch (`in_sync: true`). Aucun résultat
> d'analyse n'est inventé : les valeurs affichées dans Kibana proviennent de
> l'index `ecommerce_orders`. Les tests pytest utilisent uniquement des fixtures
> synthétiques isolées, sans écrire dans la stack réelle.

---

## Sommaire

1. [Prérequis](#prérequis)
2. [Démarrage rapide (PowerShell)](#démarrage-rapide-powershell)
3. [Obtenir le dataset Olist](#obtenir-le-dataset-olist)
4. [Configuration](#configuration)
5. [Commandes utiles](#commandes-utiles)
6. [Dashboard Kibana](#dashboard-kibana)
7. [Tests](#tests)
8. [Structure du projet](#structure-du-projet)
9. [Rapports et honnêteté des résultats](#rapports-et-honnêteté-des-résultats)
10. [Sécurité](#sécurité)
11. [Dépannage](#dépannage)
12. [Documentation](#documentation)

---

## Prérequis

- **Docker Desktop** (Windows) avec Docker Compose v2
- **Python 3.10+** (3.11+ recommandé)
- Un compte **Kaggle** pour télécharger le dataset
- ~2 Go d'espace disque pour les images Elasticsearch et Kibana

Vérification :

```powershell
docker --version
docker compose version
python --version
```

## Démarrage rapide (PowerShell)

Depuis la racine du projet :

```powershell
# 1. Dépendances Python
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 2. Configuration locale
# Si .env existe déjà avec un port personnalisé, ne l'écrasez pas.
Copy-Item .env.example .env

# 3. Services Docker
docker compose up -d
docker compose ps

# 4. Vérifier le dataset (affiche les fichiers manquants si besoin)
python -m src.ingestion.validate_dataset
```

Une fois les CSV placés dans `dataset/raw/` :

```powershell
# 5. Pipeline complet CSV -> MongoDB -> Elasticsearch
python -m src.etl.pipeline --step all --recreate-index

# 6. Vérifier les données
python -m src.mongodb.indexes
python -m src.mongodb.queries
python -m src.mongodb.aggregations
python -m src.elasticsearch.queries --validate-only
python -m src.elasticsearch.queries --group simple
python -m src.elasticsearch.queries --group advanced

# 7. Dashboard Kibana
python -m src.kibana.setup_dashboard --export-only
python -m src.kibana.setup_dashboard --import --verify
```

Ou simplement le menu interactif :

```powershell
python -m src.cli
```

Ou le script complet (arrêt propre si les CSV sont absents) :

```powershell
.\scripts\run_all.ps1
```

---

## Obtenir le dataset Olist

1. Ouvrir <https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce>
2. Accepter les règles du dataset, puis télécharger et extraire l'archive.
3. Copier les fichiers CSV dans `C:\Users\nabil\OneDrive\Desktop\nosql-ecommerce-analytics\dataset\raw\`.

Fichiers **requis** (7) :

- `olist_orders_dataset.csv`
- `olist_customers_dataset.csv`
- `olist_order_items_dataset.csv`
- `olist_products_dataset.csv`
- `olist_sellers_dataset.csv`
- `olist_order_payments_dataset.csv`
- `olist_order_reviews_dataset.csv`

Fichiers **optionnels** (2, recommandés pour les catégories traduites et la
géolocalisation) :

- `product_category_name_translation.csv`
- `olist_geolocation_dataset.csv`

Si un fichier manque, la commande suivante l'indique explicitement :

```powershell
python -m src.ingestion.validate_dataset
```

Le rapport est écrit dans `dataset/processed/validation_report.json`.

---

## Configuration

Toute la configuration passe par `.env` (voir `.env.example`). Le fichier `.env`
est ignoré par Git et ne contient que des valeurs locales de développement.

| Variable | Défaut | Description |
|---|---|---|
| `MONGO_HOST` | `localhost` | Hôte MongoDB |
| `MONGO_PORT` | `27018` dans `.env.example` | Port MongoDB publié par Compose (voir dépannage) |
| `MONGO_DATABASE` | `ecommerce_analytics` | Base MongoDB |
| `MONGO_USERNAME` / `MONGO_PASSWORD` | `admin` / `admin` | Compte local |
| `ELASTICSEARCH_HOST` / `ELASTICSEARCH_PORT` | `localhost` / `9200` | Elasticsearch |
| `ELASTICSEARCH_INDEX` | `ecommerce_orders` | Index de recherche |
| `KIBANA_PORT` | `5601` | Kibana |
| `DATASET_PATH` | `dataset/raw` | Dossier des CSV |
| `LOG_LEVEL` | `INFO` | Niveau de log |
| `BULK_BATCH_SIZE` | `500` | Taille des lots bulk |

---

## Commandes utiles

| Action | Commande PowerShell |
|---|---|
| Valider le dataset | `python -m src.ingestion.validate_dataset` |
| Pipeline complet | `python -m src.etl.pipeline --step all --recreate-index` |
| Pipeline partiel | `python -m src.etl.pipeline --step validate` |
| Importer MongoDB | `python -m src.mongodb.import_data` |
| Créer les indexes | `python -m src.mongodb.indexes` |
| Requêtes MongoDB simples | `python -m src.mongodb.queries` |
| Agrégations MongoDB | `python -m src.mongodb.aggregations` |
| Sync Elasticsearch | `python -m src.etl.mongo_to_elasticsearch --recreate` |
| Vérifier la sync | `python -m src.etl.mongo_to_elasticsearch --verify-only` |
| Créer l'index ES | `python -m src.elasticsearch.index_manager` |
| Valider la structure des requêtes ES | `python -m src.elasticsearch.queries --validate-only` |
| Exécuter les requêtes ES | `python -m src.elasticsearch.queries --group all` |
| Exporter le dashboard | `python -m src.kibana.setup_dashboard --export-only` |
| Importer + vérifier | `python -m src.kibana.setup_dashboard --import --verify` |
| Lancer les tests | `python -m pytest -q` |
| Menu interactif | `python -m src.cli` |
| Tout-en-un | `.\scripts\run_all.ps1` |
| Nettoyer les fixtures synthétiques | `python scripts/clean_test_data.py` (sans risque pour les données réelles) |
| Tout supprimer (destructif) | `python scripts/clean_test_data.py --confirm-delete-all` |
| Arrêter la stack | `docker compose down` |
| Arrêter et supprimer les volumes | `docker compose down -v` |

---

## Dashboard Kibana

Le script `src/kibana/setup_dashboard.py` génère un fichier **NDJSON réel** dans
`kibana/exports/ecommerce_dashboard.ndjson` contenant :

- 1 data view `ecommerce-orders-data-view` ;
- 3 recherches sauvegardées (toutes commandes, retards, avis ≤ 2) ;
- 12 visualisations TSVB (metric, line, bar) : revenue, orders, AOV, évolution du
  CA, statuts, catégories, états, paiements, retards, avis, top produits,
  tendance mensuelle ;
- 2 visualisations Kibana classiques (pie, table) : donut des statuts et tableau
  du CA par catégorie, pour couvrir 5 types de graphiques ;
- 1 dashboard `E-COMMERCE BUSINESS ANALYTICS` avec 14 panneaux.

Import via l'API Saved Objects (`kbn-xsrf: true`, `overwrite=true`), puis
vérification par lecture de l'objet dashboard :

```powershell
python -m src.kibana.setup_dashboard --import --verify
```

Ouvrir ensuite <http://localhost:5601> → **Dashboards** →
**E-COMMERCE BUSINESS ANALYTICS**.

> Le dashboard n'est annoncé comme existant qu'après une réponse API positive.
> Sans Kibana démarré, `--export-only` fonctionne mais n'importe rien.
>
> **Vérification réelle effectuée :** les 14 panneaux se chargent sans indicateur
> d'attente et affichent des valeurs non nulles issues d'Elasticsearch, par
> exemple **13 591 643,7** de revenu total, **99 441** commandes et **136,68**
> de panier moyen. Les graphiques catégoriels utilisent les champs Olist réels :
> `order_status`, `product_categories`, `customer_location.state`,
> `payment_methods`, `has_delivery_delay`, `review_score` et `product_ids`.
> La période restaurée du dashboard couvre 2016–2020, alors que les données
> réelles s'arrêtent en octobre 2018 ; les deux graphiques temporels affichent
> donc des buckets vides après cette date, ce qui est attendu.

---

## Tests

```powershell
python -m pytest -q
```

Les tests couvrent :

- validation des CSV (présence, colonnes, comptage) ;
- nettoyage pandas (dates, doublons, montants invalides) ;
- construction des documents MongoDB et métriques de livraison ;
- transformation Elasticsearch et mapping strict ;
- cohérence de la structure des 20 requêtes DSL (exécution réelle documentée séparément) ;
- cohérence du générateur et de l'export Kibana (19 objets, 14 panneaux, 5 types de graphiques).

Les tests utilisent des données **synthétiques isolées**, générées dans
`tests/conftest.py` : elles ne modifient ni MongoDB ni Elasticsearch. Le
dashboard, lui, est vérifié séparément sur les **99 441 documents réels** déjà
chargés dans Elasticsearch.

---

## Structure du projet

```text
nosql-ecommerce-analytics/
├─ docker-compose.yml              # MongoDB 7 / Elasticsearch 8.13 / Kibana 8.13
├─ requirements.txt
├─ .env.example                    # Configuration centralisée (sans secret)
├─ README.md
├─ dataset/
│  ├─ raw/                         # ← déposer les CSV Olist ici
│  └─ processed/                   # rapports JSON générés
├─ docs/
│  ├─ architecture.md
│  ├─ data_model.md
│  ├─ queries_explanation.md
│  └─ presentation.md
├─ elasticsearch/mappings/
│  └─ ecommerce_orders.json        # mapping strict
├─ kibana/exports/
│  └─ ecommerce_dashboard.ndjson   # dashboard exporté
├─ mongodb/scripts/create_indexes.js
├─ queries/
│  ├─ mongodb_simple_queries.js
│  ├─ mongodb_advanced_queries.js
│  ├─ elasticsearch_simple_queries.json
│  └─ elasticsearch_advanced_queries.json
├─ reports/                        # comptes rendus de phases
├─ scripts/
│  ├─ run_all.ps1                  # lancement complet PowerShell
│  └─ clean_test_data.py           # supprime les fixtures synthétiques uniquement
├─ src/
│  ├─ cli.py
│  ├─ config/settings.py
│  ├─ ingestion/                   # validation + lecture CSV
│  ├─ etl/                         # nettoyage, transformation, pipeline, sync ES
│  ├─ mongodb/                     # connexion, import, indexes, requêtes
│  ├─ elasticsearch/               # connexion, mapping, index, requêtes
│  ├─ kibana/setup_dashboard.py
│  └─ utils/                       # logs et helpers
└─ tests/                          # pytest
```

---

## Rapports et honnêteté des résultats

- `dataset/processed/validation_report.json` : état réel des CSV.
- `dataset/processed/pipeline_report.json` : état réel de l'exécution du pipeline.
- `reports/phase_*.md` : résumés des phases avec vérifications et limites.

Aucun montant, pourcentage ou classement métier n'est écrit à la main dans ces
rapports. Ils proviennent uniquement des étapes exécutées.

---

## Sécurité

Configuration de **développement local uniquement** :

- Elasticsearch sans authentification (`xpack.security.enabled=false`) ;
- MongoDB avec compte simple `admin/admin` ;
- ports exposés sur l'hôte.

Ne pas utiliser telle quelle en production. Activer TLS, la sécurité X-Pack, des
mots de passe forts et restreindre l'accès réseau.

---

## Dépannage

### Le port 27017 est déjà occupé (Windows)

Un `mongod.exe` local peut écouter sur 27017. Dans ce cas, le `.env` fourni sur
cette machine fixe `MONGO_PORT=27018` et Compose mappe le conteneur sur 27018 :
les scripts Python lisent la même variable, tout reste cohérent.

Vérification :

```powershell
Get-NetTCPConnection -LocalPort 27017 -State Listen
docker compose ps
python -c "from src.config.settings import settings; print(settings.mongo_uri)"
```

Pour revenir au port par défaut, remplacer `MONGO_PORT=27018` par `27017` dans
`.env`, puis :

```powershell
docker compose up -d --force-recreate mongodb
```

### Elasticsearch ne démarre pas (mémoire)

Augmenter la mémoire disponible pour Docker Desktop, ou réduire `ES_JAVA_OPTS`
dans `docker-compose.yml`. Vérifier :

```powershell
docker logs nosql_ecommerce_elasticsearch
curl http://localhost:9200/_cluster/health
```

### Kibana met du temps à être prêt

```powershell
docker logs nosql_ecommerce_kibana
curl http://localhost:5601/api/status
```

### La validation échoue

Vérifier les noms exacts des CSV dans `dataset/raw/` et relancer :

```powershell
python -m src.ingestion.validate_dataset
```

---

## Documentation

- [Architecture](docs/architecture.md)
- [Modèle de données](docs/data_model.md)
- [Explication des requêtes](docs/queries_explanation.md)
- [Guide de soutenance](docs/presentation.md)
- [Rapports de phases](reports/)
- [Vérification réelle de la stack](reports/verification.md)
