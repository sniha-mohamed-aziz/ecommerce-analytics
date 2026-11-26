# Modèle de données

## 1. Modèle MongoDB

Base : `ecommerce_analytics` ( configurable via `MONGO_DATABASE` ).

### `orders` — collection enrichie (1 document par commande)

| Champ | Type | Origine / remarque |
|---|---|---|
| `_id`, `order_id` | string | Identifiant Olist, garantit l'idempotence |
| `customer_id`, `customer_unique_id`, `customer_state` | string | Client |
| `customer_location` | object | `city`, `state`, `zip_code_prefix`, `geo.lat/lon` |
| `order_status` | string | `delivered`, `canceled`, ... |
| `order_purchase_timestamp` | **BSON datetime** | Champ temporel principal |
| `order_approved_at`, `order_delivered_carrier_date`, `order_delivered_customer_date`, `order_estimated_delivery_date` | datetime \| null | Dates du cycle de vie |
| `products[]` | array (borné) | `product_id`, `product_category`, `price`, `freight_value`, ... |
| `sellers[]` | array (borné) | `seller_id`, `seller_city`, `seller_state` |
| `payment_information[]` | array (borné) | `payment_type`, `payment_value`, `payment_installments` |
| `payment_methods[]`, `product_categories[]` | array | Listes dédupliquées pour filtres |
| `total_order_value`, `total_payment_value`, `total_freight_value` | float | Sommes calculées |
| `item_count` | int | Nombre d'articles |
| `review_information` | object \| null | Détails de l'avis |
| `review_score` | int \| null | Note dénormalisée pour filtrage rapide |
| `delivery_delay_days`, `shipping_days` | int \| null | Métriques calculées |
| `is_delivered`, `has_delivery_delay` | bool | Indicateurs dérivés |

### Collections de référence

| Collection | `_id` | Champs clés |
|---|---|---|
| `customers` | `customer_id` | `customer_unique_id`, `customer_location` |
| `products` | `product_id` | `product_category_name`, `product_category_name_english`, dimensions |
| `sellers` | `seller_id` | `seller_city`, `seller_state`, `seller_zip_code_prefix` |
| `reviews` | `review_id` | `order_id`, `review_score`, dates et commentaires |

### Choix de modélisation

- **Embarquement borné** : les enfants d'une commande restent peu nombreux (items,
  paiements, vendeurs), ce qui évite un `$lookup` pour les écrans détaillés.
- **Références** : les entités partagées restent dans leur collection pour ne pas
  dupliquer les attributs produits/clients et permettre les agrégations `$lookup`.
- **`_id` métier** : utiliser l'identifiant Olist rend les imports idempotents.

### Vue de modélisation (schéma NoSQL)

La vue ci-dessous présente les cinq collections, leurs champs clés et leurs
références. Elle est fournie au format Mermaid (versionnable) et correspond au
schéma affiché dans la diapositive 6 de la présentation. C'est une vue de
modélisation équivalente à celle que l'on obtient avec Mongo Modeler.

```mermaid
erDiagram
    orders {
        string order_id PK
        string customer_id FK
        string customer_state
        string order_status
        datetime order_purchase_timestamp
        array products
        array sellers
        array payment_information
        array product_categories
        float total_order_value
        int item_count
        int review_score
        bool is_delivered
    }
    customers {
        string customer_id PK
        string customer_unique_id
        object customer_location
    }
    products {
        string product_id PK
        string product_category_name_english
        object dimensions
    }
    sellers {
        string seller_id PK
        string seller_city
        string seller_state
    }
    reviews {
        string review_id PK
        string order_id FK
        int review_score
        datetime review_creation_date
    }

    customers ||--o{ orders : "customer_id"
    products ||--o{ orders : "product_id (products[])"
    sellers ||--o{ orders : "seller_id (sellers[])"
    orders ||--o| reviews : "order_id"
```

### Index MongoDB (18)

- `orders` : date d'achat, statut, client, état+date, valeur, catégories,
  note, statut+date.
- `customers` : `customer_unique_id`, état, ville.
- `products` : catégorie anglaise, catégorie portugaise, index texte.
- `sellers` : état, ville.
- `reviews` : `order_id`, `review_score`.

## 2. Modèle Elasticsearch

Index : `ecommerce_orders` (configurable). Mapping dans
`elasticsearch/mappings/ecommerce_orders.json`.

- `dynamic: strict` : tout champ non déclaré est rejeté, ce qui protège la
  qualité du schéma.
- `keyword` pour les filtres exacts (`order_status`, `product_categories`,
  `product_ids`, `seller_ids`, `customer_location.state`, ...).
- `text` pour `search_text` (recherche plein texte sur catégories, ville, statut)
  et les commentaires d'avis.
- `nested` pour `products`, `sellers` et `payment_information` : les tableaux
  d'objets gardent leur relation interne.
- `geo_point` pour `customer_location.geo`, avec validation des bornes du Brésil
  (lat ∈ [-35, 5], lon ∈ [-75, -34]).
- `date` pour les 6 dates de la commande et les 2 dates de l'avis.
- `float` pour les montants, `integer` pour les comptes et notes, `boolean` pour
  les indicateurs.

`transform_for_es()` ne produit **que** les champs du mapping ; une liste blanche
est vérifiée avant l'indexation (`validate_document`).

## 3. Dérivations calculées

| Métrique | Définition |
|---|---|
| `total_order_value` | Σ `price` des items de la commande |
| `total_freight_value` | Σ `freight_value` des items |
| `total_payment_value` | Σ `payment_value` des paiements |
| `item_count` | Nombre d'items |
| `shipping_days` | `(order_delivered_customer_date - order_purchase_timestamp).days` |
| `delivery_delay_days` | `(delivered_customer_date - estimated_delivery_date).days` |
| `has_delivery_delay` | `delivery_delay_days > 0` |
| `is_delivered` | `order_status == "delivered"` et date de livraison présente |

Les valeurs absentes restent `null` (jamais 0) pour ne pas falsifier les analyses.

## 4. Qualité et idempotence

- Les dates pandas sont converties en `datetime` Python avant insertion MongoDB.
- Les NaN pandas sont convertis en `None` / `null`.
- Les réimports remplacent le document par `_id` : aucun doublon.
- La resynchronisation Elasticsearch utilise `_id = order_id`.
- Aucune statistique n'est produite sans dataset réel.
