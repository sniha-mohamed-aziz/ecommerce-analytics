# Contrôle qualité de la présentation

Date : 25 novembre 2026.

## Livrables

| Fichier | État | Taille |
|---|---|---|
| `docs/presentation/NoSQL_Ecommerce_Analytics_Presentation.pptx` | ouvert avec succès dans PowerPoint COM (version 16.0) | 493 328 octets |
| `docs/presentation/NoSQL_Ecommerce_Analytics_Presentation.pdf` | exporté depuis le PPTX via PowerPoint COM, 18 pages | 611 116 octets |
| `docs/presentation/Presentation_Script_FR.md` | 18 sections, durée cumulée 10 min 10 s | 11 075 octets |
| `docs/presentation/screenshots/` | 5 captures réelles (dashboard final à 14 panneaux, Docker, MongoDB, Elasticsearch) | — |
| `docs/presentation/assets/` | 4 logos réels (MongoDB, Elasticsearch, Kibana, Docker) | — |

## Vérifications automatiques

- **Diapositives** : 18 dans le PPTX, 18 pages dans le PDF.
- **Notes orales** : présentes sur les 18 diapositives, toutes identiques au script Markdown (18/18), aucune note courte.
- **Formes** : 0 forme hors limites de la zone 13,333 × 7,5 pouces.
- **Texte** : 0 fragment de texte du PPTX absent du PDF (comparaison normalisée paragraphe par paragraphe), 0 chevauchement de blocs de texte dans le PDF.
- **Images** : 18 images au total, réparties sur les diapositives 1, 8, 9, 10, 13, 17 et 18 ; toutes les captures proviennent de la stack locale réelle.
- **Chiffres** : 72 jetons numériques extraits et confrontés aux rapports validés (`reports/audit_final.md`, `reports/verification.md`, `pipeline_report.json`) ; aucun chiffre synthétique.
- **Orthographe** : relection française des 18 notes et des textes visibles ; corrections appliquées avant l’export final.
- **Cohérence** : dashboard annoncé et capturé avec 14 panneaux et 5 types de graphiques (`metric`, `line`, `bar`, `pie`, `table`), en accord avec `src/kibana/setup_dashboard.py`, `tests/test_elasticsearch.py`, `README.md` et les rapports.

## Contraintes du cahier des charges couvertes

1. Choix et justification des données — diapositives 4 et 5.
2. Source du dataset (Olist, Kaggle) — diapositive 4.
3. Nettoyage — diapositive 7.
4. Modélisation NoSQL, collections, champs et vue de schéma dédiée — diapositive 6 et `docs/data_model.md` (vue Mermaid équivalente à un schéma Mongo Modeler).
5. Docker et services — diapositive 9.
6. Communication MongoDB → Elasticsearch — diapositive 10.
7. Transfert, vérification et requêtes — diapositives 10, 11 et 12.
8. Dashboard Kibana, 5 types de graphiques — diapositive 13.
9. Documentation et démonstration — script de soutenance, captures et rapport.

## Limites assumées

- Le nom de l’étudiant est renseigné sur la page de garde : SNIHA MOHAMED AZIZ.
- La sécurité Elasticsearch/Kibana est désactivée pour l’usage local uniquement (non-production).
- Le rendu visuel a été contrôlé par géométrie, extraction PDF et correspondance des textes ; l’ouverture effective du PPTX/PDF a été validée par PowerPoint COM et PyMuPDF.
