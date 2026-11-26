# Audit final — NoSQL E-Commerce Analytics

Date de l’audit : **2026-11-25**. Tous les résultats ci-dessous proviennent de
commandes réellement exécutées sur la stack locale. Aucun service, import,
requête ou résultat n’est supposé fonctionnel sans vérification.

## Fonctionnalités opérationnelles

- **Stack Docker** : MongoDB `7.0`, Elasticsearch `8.13.4`, Kibana `8.13.4`.
  `docker compose config --quiet` est valide et les trois conteneurs sont
  `healthy` (`27018->27017`, `9200`, `5601`).
- **Données réelles Olist** : 9 CSV présents et validés dans `dataset/raw/`
  (`validation.ok = true`, `missing_required = []`).
- **MongoDB** : 5 collections avec 99 441 commandes, 99 441 clients,
  32 951 produits, 3 095 vendeurs et 98 410 avis. 18 index nommés sont créés.
  Les `_id` sont les identifiants Olist ; les imports par `ReplaceOne` sont
  idempotents.
- **Elasticsearch** : 99 441 documents dans `ecommerce_orders`, `_id =
  order_id`, mapping `dynamic: strict` avec `nested`, `geo_point`,
  `product_ids`, `seller_ids` et `products.seller_id = keyword`.
- **Pipeline ETL** : CSV → nettoyage pandas → enrichment MongoDB → Elasticsearch.
  Dernier rapport réel : `successful_bulk_operations = 99441`,
  `failed_bulk_operations = 0`, `indexed_in_elasticsearch = 99441`,
  `in_sync = true`.
- **Requêtes** : 10 requêtes MongoDB simples, 10 agrégations MongoDB, 10 requêtes
  Elasticsearch simples et 10 avancées, toutes exécutées avec succès.
- **Cohérence métier vérifiée** : le CA vendeur calculé par article vaut
  **13 221 498,11**, exactement le CA des commandes livrées
  (**13 221 498,11** sur 96 478 commandes), sans double comptage.
- **Dashboard Kibana** : `E-COMMERCE BUSINESS ANALYTICS`, 14 panneaux, 14
  références, 1 data view, 3 saved searches et 14 visualisations couvrant
  5 types de graphiques (metric, line, bar, pie, table). Vérifié par
  API Saved Objects **et** dans le navigateur : 14 panneaux rendus,
  `embeddablePanelLoadingIndicator = 0`, valeurs réelles
  **13,591,643.7**, **99,441** et **136.68**.
- **Documentation et CLI** : README, rapports de phases, guide de soutenance,
  CLI interactive et script PowerShell tout-en-un cohérents avec le code.
- Aucun `TODO`, `FIXME`, corps de fonction vide ou résultat analytique fabriqué
  n’a été trouvé dans `src/` ou `scripts/`. Les seules données synthétiques sont
  les fixtures isolées de `tests/conftest.py`, explicitement documentées.

## Tests réussis

| Commande exécutée | Résultat observé |
|---|---|
| `python -m compileall -q src tests scripts` | OK |
| `python -m pytest -q` | **16 passed** (1,18 s au dernier run) |
| `docker compose config --quiet` | OK |
| `python -m src.ingestion.validate_dataset` | `Validation : OK`, 9 CSV, 0 manquant |
| `python -m src.etl.pipeline --step all --recreate-index` | 99 441 importés, 99 441 indexés, `in_sync: true` |
| `python -m src.etl.mongo_to_elasticsearch --verify-only` | `{'mongodb_orders': 99441, 'elasticsearch_documents': 99441, 'in_sync': True}` |
| `python -m src.mongodb.indexes` | 8 + 3 + 3 + 2 + 2 = **18 index** |
| `python -m src.mongodb.queries` | 10 blocs, code de sortie `0` |
| `python -m src.mongodb.aggregations` | 10 blocs, code de sortie `0` |
| `python -m src.elasticsearch.queries --validate-only` | `{'simple': 10, 'advanced': 10}` |
| `python -m src.elasticsearch.queries --group all` | 20 requêtes exécutées, 0 erreur |
| `python -m src.kibana.setup_dashboard --import --verify` | `successCount: 19`, 14 panneaux, code `0` |
| `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/run_all.ps1 -NoRecreateIndex` | `=== Termine ===`, `CHILD_EXIT=0`, 16 passed |
| `python scripts/clean_test_data.py` | 0 document synthétique supprimé, Elasticsearch intact |
| API Kibana `/api/status` et `/api/saved_objects/_find` | `available`, 14/1/1/3 objets, 14 panneaux |
| Vérification navigateur Kibana | 14 panneaux, 0 indicateur de chargement, données réelles dans le pie et la table |

Valeurs Elasticsearch contrôlées après réindexation : somme de
`total_order_value = 13591643.699916363`, période
`2016-09-04T21:15:19.000Z` → `2018-10-17T17:30:18.000Z`.

## Problèmes corrigés

| Problème constaté | Correction appliquée et vérifiée |
|---|---|
| `scripts/run_all.ps1` pouvait afficher « Termine » malgré des échecs natifs | Contrôles explicites de `$LASTEXITCODE` après chaque étape Docker, ETL, requêtes, dashboard et tests ; exécution complète vérifiée avec sortie `0`. |
| Les boucles de requêtes Python interceptaient les exceptions et sortaient avec `0` | `run_all()` MongoDB et `run_queries()` Elasticsearch lèvent désormais une erreur et terminent avec un code non nul. |
| Le pipeline continuait avec un dataset invalide | `main()` termine avec `SystemExit(1)` si `validation.ok` est faux. |
| `.env.example` exposait `MONGO_PORT=27017` alors que la stack utilise 27018 | Valeur corrigée à `27018` dans `.env.example` et avertissement ajouté au README avant `Copy-Item`. |
| Le CA des vendeurs double-comptait les commandes multi-vendeurs (1 278 cas) | Calcul remplacé par la somme de `products.price` ; mapping/transformation enrichis avec `products.seller_id`. Égalité exacte vérifiée avec le CA livré de référence. |
| L’association item → vendeur dépendait de l’ordre des lignes CSV | Key de correspondance `(order_id, order_item_id)` au lieu d’un index positionnel. |
| La progression Elasticsearch était silencieuse (`yield_ok=False`) | `yield_ok=True`, comptage des réussites/échecs et champs `successful_bulk_operations` / `failed_bulk_operations` dans le rapport. |
| `in_sync` était un entier `1` alors que la documentation annonçait `true` | Retour booléen ; rapport régénéré avec `in_sync: true`. |
| Le rapport d’import comptait des opérations bulk, pas l’état réel | `mongodb_import` rapporte désormais les documents réellement stockés via `count_documents({})`. |
| Requêtes de démonstration sans résultat (`00000`, `furniture`, `beauty`) | Remplacées par des valeurs réellement présentes dans Olist (`9ef432eb...`, `furniture_decor`, `health_beauty`) dans les fichiers Python/JS/JSON. Vérifié : 6 449 hits pour `furniture_decor`, 8 836 pour `health_beauty`. |
| `--validate-only` ne validait que le JSON, pas la structure des requêtes | Contrôle de `name`, `description` et d’un corps contenant `query` ou `aggs` ; documentation précisée (« validation structurelle »). |
| Le test Kibana n’inspectait pas le NDJSON exporté | Le test existant compare désormais les 19 objets exportés au générateur et vérifie les 5 types de graphiques ; le nombre total de tests reste 16. |
| Le cahier des charges exige 5 types de graphiques, le dashboard n’en avait que 3 | Ajout de `Orders by Status (Donut)` (pie) et `Revenue by Category (Table)` (table) au générateur et au dashboard ; import `successCount: 19`, 14 panneaux rendus sans indicateur de chargement. |
| `--verify` Kibana pouvait échouer silencieusement | Le CLI termine maintenant avec un code non nul en cas d’échec API. La portée metadata-only est documentée. |
| `scripts/clean_test_data.py` supprimait toutes les données par défaut | Suppression limitée aux identifiants synthétiques connus ; `--confirm-delete-all` explicite requis pour tout supprimer. Vérifié : 0 suppression sur les données réelles. |
| Paliers de retards de livraison mal libellés et outliers négatifs classés « 90+ jours » | Bornes étendues et libellés de plages explicites dans Python et dans le miroir `queries/mongodb_advanced_queries.js`. |
| Script mongosh utilisait le port 27017 | Commentaire d’usage corrigé vers 27018 avec indication de `MONGO_PORT`. |
| Imports inutilisés (`timedelta`, `Path`) | Supprimés ; compilation et tests verts. |

## Problèmes non résolus

Aucun blocage fonctionnel n’est identifié. Limites connues et assumées :

- Le `mongod.exe` local de l’utilisateur sur `27017` n’a pas été arrêté ; la
  stack Docker utilise volontairement `27018`.
- La sécurité Elasticsearch/Kibana reste désactivée pour un usage local ; cette
  configuration est explicitement **non-production** (pas de TLS, pas de
  X-Pack security, identifiants `admin/admin` pour MongoDB).
- La plage temporelle du dashboard va jusqu’au 31 décembre 2020 alors que le
  dataset réel s’arrête au 17 octobre 2018. Les buckets vides après cette date
  sont donc attendus, pas une absence de données.
- `--verify` valide les métadonnées du dashboard via l’API Saved Objects. Le
  rendu effectif des 14 panneaux est vérifié manuellement dans le navigateur,
  mais n’est pas automatisé dans pytest.
- Le client Python `elasticsearch==8.13.2` et le serveur `8.13.4` sont sur des
  patchs différents ; la plage `>=8.13,<8.14` est respectée et aucune erreur
  de compatibilité n’a été observée.

## Commandes exactes pour lancer le projet

Depuis la racine `C:\Users\nabil\OneDrive\Desktop\nosql-ecommerce-analytics`,
dans PowerShell :

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }

docker compose up -d
docker compose ps

python -m src.ingestion.validate_dataset
python -m src.etl.pipeline --step all --recreate-index

python -m src.mongodb.indexes
python -m src.mongodb.queries
python -m src.mongodb.aggregations

python -m src.elasticsearch.queries --validate-only
python -m src.elasticsearch.queries --group all
python -m src.etl.mongo_to_elasticsearch --verify-only

python -m src.kibana.setup_dashboard --import --verify
python -m pytest -q
```

Ou en une seule commande (version vérifiée, sans recréation d’index) :

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\run_all.ps1 -NoRecreateIndex
```

Accès après démarrage :

- Kibana : <http://localhost:5601> → **Dashboards** →
  **E-COMMERCE BUSINESS ANALYTICS**
- Elasticsearch : <http://localhost:9200>
- MongoDB : `mongodb://admin:admin@localhost:27018/ecommerce_analytics?authSource=admin`
