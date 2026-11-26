# Guide de soutenance (10 minutes)

## Objectif de la démonstration

Montrer un pipeline NoSQL complet et reproductible : données Olist → Python →
MongoDB → Elasticsearch → Kibana, avec 20 requêtes par moteur, des tests et un
dashboard réellement importé.

## Règle d'honnêteté

Les CSV Olist ne sont pas fournis dans le dépôt. Si `dataset/raw/` est vide,
**ne prétendez pas** que les chiffres affichés sont réels. Présentez :
- la structure et le code livrés ;
- le rapport de validation qui liste les fichiers manquants ;
- les tests sur jeu synthétique ;
- puis, uniquement si le dataset a été téléchargé, les résultats réels.

## Déroulé proposé

### 0–1 min — Contexte

> « Je construis une plateforme d'analytics e-commerce sur le dataset brésilien
> Olist. Le but est de comparer deux modèles NoSQL : MongoDB pour les documents
> enrichis et Elasticsearch pour la recherche et les agrégations, puis de
> restituer les résultats dans Kibana. »

### 1–2 min — Architecture

Montrer `docs/architecture.md` : les 3 conteneurs Docker, les ports, les volumes,
le réseau commun et les healthchecks.

### 2–3 min — Jeu de données

Ouvrir `dataset/processed/validation_report.json`. Expliquer les 7 fichiers
requis et les 2 optionnels, et où les télécharger
(`https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce`).

### 3–4 min — Ingestion et qualité

```powershell
python -m src.ingestion.validate_dataset
python -m src.etl.pipeline --step validate
```

Montrer le nettoyage, la gestion des dates, des doublons et des valeurs manquantes.

### 4–5 min — MongoDB

```powershell
python -m src.mongodb.import_data
python -m src.mongodb.indexes
python -m src.mongodb.queries
python -m src.mongodb.aggregations
```

Expliquer le document `orders` enrichi, les 18 index et l'idempotence par `_id`.

### 5–6 min — Elasticsearch

```powershell
python -m src.etl.mongo_to_elasticsearch --recreate
python -m src.elasticsearch.queries --validate-only
python -m src.elasticsearch.queries --group advanced
```

Montrer le mapping strict, les champs `nested`, le `geo_point` et `_id = order_id`.

### 6–7 min — Kibana

```powershell
python -m src.kibana.setup_dashboard --export-only
python -m src.kibana.setup_dashboard --import --verify
```

Montrer le dashboard « E-COMMERCE BUSINESS ANALYTICS », ses 14 visualisations et ses 5 types de graphiques (metric, line, bar, pie, table).
Ouvrir `http://localhost:5601`.

### 7–8 min — Tests

```powershell
python -m pytest -q
```

Expliquer que les tests utilisent des données **synthétiques** et vérifient la
transformation, le mapping, les métriques, l'idempotence et le dashboard exporté.

### 8–9 min — Résultats réels (si dataset présent)

```powershell
python -m src.etl.pipeline --step all --recreate-index
Get-Content dataset/processed/pipeline_report.json
```

Ne lire que les chiffres produits par le rapport, jamais des valeurs inventées.

### 9–10 min — Conclusion

Points forts : reproductibilité, idempotence, schéma strict, sécurité documentée,
séparation des couches, tests automatisés.
Limites : configuration locale non-production, données absentes par défaut,
Kibana nécessite un import manuel des saved objects.

## Questions fréquentes

**Pourquoi MongoDB et Elasticsearch ?**
MongoDB stocke le document métier complet ; Elasticsearch apporte la recherche
et les agrégations rapides pour Kibana.

**Pourquoi `_id = order_id` ?**
Pour pouvoir relancer l'import ou la synchronisation sans créer de doublons.

**Que se passe-t-il si les CSV manquent ?**
La validation échoue explicitement et le pipeline s'arrête ; aucun chiffre n'est
simulé.

**Le dashboard est-il vraiment créé ?**
Le NDJSON est généré dans `kibana/exports/` puis importé par l'API Saved Objects.
Sa présence est confirmée par `python -m src.kibana.setup_dashboard --verify`.

**Comment arrêter la stack ?**
`docker compose down` (ajouter `-v` pour supprimer les volumes).
