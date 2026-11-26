# Script de soutenance — NoSQL E-Commerce Analytics Platform

Durée cible : **10 minutes** (durée cumulée des notes : 10 min 10 s).

Ces notes reprennent exactement les notes intégrées au fichier PPTX. Elles sont écrites pour être dites naturellement, sans lire les diapositives mot pour mot. Les chiffres cités ont été vérifiés sur la stack locale le 25 novembre 2026.

## Diapositive 1 — Page de garde

*Temps indicatif : 0:15*

Bonjour. Je présente aujourd’hui une plateforme d’analytics e-commerce construite sur le jeu de données public brésilien Olist. Le projet suit l’architecture 4 du cahier des charges : MongoDB, puis Elasticsearch, puis Kibana, le tout déployé avec Docker Compose. Je vais montrer les choix de modélisation, le transfert vérifié entre les deux bases, les requêtes et enfin le dashboard. Mon nom et ma classe sont indiqués sur la diapositive.

## Diapositive 2 — Contexte et problématique

*Temps indicatif : 0:30*

Le commerce électronique génère des données très hétérogènes : une commande contient des articles, des paiements, un client, un vendeur, des dates et parfois un avis. Un modèle relationnel obligerait à multiplier les jointures. La question que je pose est affichée à droite : comment exploiter ces données avec des technologies NoSQL pour obtenir des analyses utiles ? Ma réponse est de combiner un stockage documentaire, un moteur de recherche et un outil de visualisation.

## Diapositive 3 — Objectifs du projet

*Temps indicatif : 0:25*

J’ai structuré le travail en sept objectifs. Les quatre premiers couvrent les données et MongoDB, les deux suivants la synchronisation et la visualisation, et le dernier l’automatisation. Ce découpage correspond directement aux sept points demandés dans le cahier des charges.

## Diapositive 4 — Dataset et source des données

*Temps indicatif : 0:35*

J’utilise un jeu de données réel et public : le dataset Olist brésilien, disponible sur Kaggle. Il contient neuf fichiers CSV. Vous voyez les volumes réels relevés par la validation : 99 441 commandes, 112 650 lignes d’articles, 103 886 lignes de paiements et plus d’un million de points géographiques. Cette diversité justifie de ne pas tout stocker de la même manière : j’ai cinq familles de données, relationnelle, temporelle, géographique, numérique et textuelle.

## Diapositive 5 — Choix et justification de MongoDB

*Temps indicatif : 0:35*

Le cahier des charges propose six architectures ; j’ai choisi l’architecture 4. MongoDB est adapté parce qu’une commande Olist est naturellement un document : elle contient une liste d’articles, de paiements et de vendeurs. Les données sont semi-structurées : certains avis ou dates de livraison manquent, ce qui est géré par null. Enfin les dix agrégations et les dix-huit index montrent que le modèle documentaire sait répondre aux questions métier.

## Diapositive 6 — Modélisation MongoDB

*Temps indicatif : 0:45*

La base s’appelle ecommerce_analytics et contient cinq collections. Le schéma affiché présente les collections et leurs champs, avec les références vers customers, products et sellers. La collection orders est enrichie : elle embarque les articles, les vendeurs et les paiements de la commande, et conserve des listes de catégories pour filtrer rapidement. Les quatre autres collections servent de référentiels. J’ai dix-huit index répartis sur les cinq collections. Le point important est le choix des identifiants Olist comme _id : relancer l’import remplace le document au lieu de créer un doublon.

## Diapositive 7 — Nettoyage et ingestion

*Temps indicatif : 0:40*

Les CSV sont lus en chaînes pour préserver les zéros initiaux des codes postaux. La validation vérifie les neuf fichiers et leurs colonnes. Le nettoyage convertit les dates et les montants, supprime les lignes sans clé ou hors bornes, et déduplique les avis : 99 224 lignes brutes donnent 98 410 avis. La géolocalisation passe de 1 000 163 à 1 000 123 lignes après contrôle des bornes brésiliennes. L’import MongoDB utilise des lots de cinq cents et des upserts par identifiant.

## Diapositive 8 — Architecture globale

*Temps indicatif : 0:35*

Voici l’architecture complète. À gauche, les CSV Olist alimentent le script Python qui valide, nettoie et transforme les données. MongoDB stocke les documents enrichis. Un second script Python lit MongoDB, transforme chaque commande pour Elasticsearch et l’indexe en bulk. Kibana lit l’index Elasticsearch et affiche le dashboard. MongoDB, Elasticsearch et Kibana sont dans le même réseau Docker Compose, avec des ports distincts et des volumes persistants.

## Diapositive 9 — Déploiement Docker

*Temps indicatif : 0:30*

Le déploiement repose sur un seul fichier docker-compose.yml avec trois services. MongoDB expose le port 27018 sur l’hôte parce qu’un mongod local occupe déjà le 27017 ; Elasticsearch utilise 9200 et Kibana 5601. Chaque service a un healthcheck et les trois conteneurs sont healthy dans la sortie réelle affichée. Les deux bases conservent leurs données dans des volumes nommés. Cette configuration est volontairement simplifiée pour un usage local et n’est pas destinée à la production.

## Diapositive 10 — Communication MongoDB → Elasticsearch

*Temps indicatif : 0:45*

La communication entre les deux bases est assurée par un script Python, pas par Logstash. Il lit les commandes enrichies, applique une liste blanche de champs, valide les coordonnées, puis envoie les documents par lots de cinq cents. Chaque document reçoit comme identifiant l’order_id, ce qui permet de relancer la synchronisation sans doublon. Le rapport réel indique 99 441 opérations réussies, zéro échec et in_sync à true ; j’ai aussi rejoué la vérification depuis le shell.

## Diapositive 11 — Requêtes MongoDB

*Temps indicatif : 0:45*

J’ai écrit dix requêtes simples : find avec projection, filtres exacts, comparaisons, recherche par client, par catégorie ou par période. Les dix requêtes avancées utilisent des pipelines : CA mensuel, top catégories, panier moyen, paiements, vendeurs avec lookup, buckets de retard, avis et facet. Les deux listes sont exécutées par des modules Python et aussi fournies en miroir mongosh. Les vingt blocs ont été exécutés sur les données réelles sans erreur. Le point délicat corrigé était le calcul du chiffre d’affaires vendeur, qui comptait deux fois les commandes multi-vendeurs.

## Diapositive 12 — Requêtes Elasticsearch

*Temps indicatif : 0:40*

Les requêtes Elasticsearch sont stockées au format JSON et exécutées par un module Python. Les simples couvrent match, term, range, exists, bool et la pagination ; les avancées utilisent les agrégations : par mois, par catégorie avec nested, par État, statistiques, top produits, vendeurs avec reverse_nested, paiements, délais et avis. La différence avec MongoDB est importante : MongoDB gère le document métier et les pipelines, Elasticsearch est optimisé pour la recherche et les agrégations rapides qui alimentent Kibana.

## Diapositive 13 — Dashboard Kibana

*Temps indicatif : 0:50*

Le dashboard s’appelle E-COMMERCE BUSINESS ANALYTICS. Il contient quatorze panneaux et cinq types de graphiques : les indicateurs de revenu, commandes et panier moyen, les courbes d’évolution, les barres catégorielles, un donut des statuts et un tableau du chiffre d’affaires par catégorie. La capture affichée est réelle : elle provient du navigateur connecté à Kibana. J’ai vérifié qu’aucun panneau ne reste en chargement et que les valeurs affichées viennent bien des 99 441 documents Elasticsearch. Les trois indicateurs principaux sont 13 591 643,7 de revenu, 99 441 commandes et 136,68 de panier moyen.

## Diapositive 14 — Analyse et interprétation

*Temps indicatif : 0:50*

Ces chiffres ont été recalculés depuis les données réelles. Le pic mensuel est novembre 2017 avec 987 765,37 reais et 7 289 commandes livrées. La catégorie health_beauty arrive en tête du chiffre d’affaires avec 1 233 131,72 reais. São Paulo concentre 41 746 commandes. Le paiement par carte de crédit domine avec 76 505 commandes. Sur les 96 476 commandes livrées datées, 6 535 sont en retard, soit 6,77 pour cent. Enfin, la note maximale représente 56 762 avis sur 98 167, pour une moyenne de 4,09 sur 5. Chaque graphique répond donc à une question métier précise.

## Diapositive 15 — Difficultés et solutions

*Temps indicatif : 0:30*

J’ai rencontré six difficultés concrètes. Les données contenaient des avis dupliqués et des coordonnées hors bornes. Le premier calcul du chiffre d’affaires vendeur comptait deux fois les commandes avec plusieurs vendeurs. Il a fallu gérer la différence de patch entre le client et le serveur Elasticsearch, l’ordre de démarrage des conteneurs, le silence du bulk et le conflit sur le port 27017. Chaque fois, la solution a été appliquée dans le code puis vérifiée par une commande ou une API.

## Diapositive 16 — Limites et perspectives

*Temps indicatif : 0:25*

Je distingue clairement ce qui est réalisé de ce qui est envisagé. À gauche : l’import idempotent, les dix-huit index, les requêtes, la synchronisation vérifiée, le dashboard et les tests. À droite : une synchronisation incrémentale, l’optimisation des performances, l’automatisation des tests de rendu, de nouvelles sources et des analyses prédictives. Cassandra n’a pas été retenu ici, car le cahier des charges demande de choisir une seule architecture.

## Diapositive 17 — Conclusion

*Temps indicatif : 0:25*

Pour conclure, les sept exigences du cahier des charges sont couvertes et vérifiées. MongoDB apporte la souplesse du document, Elasticsearch la puissance de recherche et d’agrégation, Kibana la restitution visuelle et Docker la reproductibilité. Ce projet m’a permis de pratiquer la modélisation NoSQL, le nettoyage de données, les requêtes DSL, l’automatisation et surtout la vérification systématique des résultats avant de les présenter.

## Diapositive 18 — Merci

*Temps indicatif : 0:10*

Je vous remercie pour votre attention et je suis prêt à répondre à vos questions, notamment sur les choix de modélisation, le transfert MongoDB vers Elasticsearch ou la construction du dashboard.

## Règles à respecter pendant la démonstration

- Ouvrir le dashboard depuis <http://localhost:5601> → **Dashboards** → **E-COMMERCE BUSINESS ANALYTICS**.
- Ne citer que les valeurs produites par les commandes du projet : `pipeline_report.json`, `verify_sync()` et l’API Saved Objects.
- Si les CSV Olist sont absents, la validation échoue explicitement : ne jamais présenter de chiffres simulés.
- Le `mongod.exe` local sur 27017 ne doit pas être arrêté ; la stack utilise 27018.
