# Phase 1 — Fondations et infrastructure

## Résumé

Mise en place de la structure du projet et de la stack Docker Compose locale.

## Fichiers créés / modifiés

- `docker-compose.yml` : MongoDB 7.0, Elasticsearch 8.13.4, Kibana 8.13.4, volumes, healthchecks, réseau `ecommerce-net`, `restart: unless-stopped`.
- `requirements.txt` : pandas, pymongo, elasticsearch 8.13.x, python-dotenv, requests, pytest.
- `.env.example`, `.gitignore`
- `src/config/settings.py` : configuration centralisée via dataclass immuable.
- `src/utils/logger.py`, `src/utils/helpers.py`, `src/__init__.py` et sous-packages.

## Vérifications

- `python -m compileall -q src` → OK.
- `docker compose config --quiet` → OK.

## Erreurs restantes

Aucune à cette phase. La sécurité est volontairement simplifiée et documentée
comme non-production.

## Décision

Versions alignées : client Python `elasticsearch>=8.13,<8.14` avec serveur 8.13.4.
