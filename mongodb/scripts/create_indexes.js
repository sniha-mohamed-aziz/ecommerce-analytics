// Alternative index creation script for mongosh (the Python version is canonical).
// Usage: mongosh "mongodb://admin:admin@localhost:27018/?authSource=admin" \
//   --file mongodb/scripts/create_indexes.js
// Remplacez 27018 par MONGO_PORT si vous avez modifié .env.
db = db.getSiblingDB("ecommerce_analytics");

db.orders.createIndex({ order_purchase_timestamp: -1 }, { name: "idx_orders_purchase_date" });
db.orders.createIndex({ order_status: 1 }, { name: "idx_orders_status" });
db.orders.createIndex({ customer_id: 1 }, { name: "idx_orders_customer" });
db.orders.createIndex({ customer_state: 1, order_purchase_timestamp: -1 }, { name: "idx_orders_state_date" });
db.orders.createIndex({ total_order_value: -1 }, { name: "idx_orders_value" });
db.orders.createIndex({ product_categories: 1 }, { name: "idx_orders_categories" });
db.orders.createIndex({ review_score: 1 }, { name: "idx_orders_review_score" });
db.orders.createIndex({ order_status: 1, order_purchase_timestamp: -1 }, { name: "idx_orders_status_date" });

db.customers.createIndex({ customer_unique_id: 1 }, { name: "idx_customers_unique" });
db.customers.createIndex({ "customer_location.state": 1 }, { name: "idx_customers_state" });
db.customers.createIndex({ "customer_location.city": 1 }, { name: "idx_customers_city" });

db.products.createIndex({ product_category_name_english: 1 }, { name: "idx_products_category" });
db.products.createIndex({ product_category_name: 1 }, { name: "idx_products_category_pt" });
db.products.createIndex({ product_category_name_english: "text" }, { name: "txt_products_category" });

db.sellers.createIndex({ seller_state: 1 }, { name: "idx_sellers_state" });
db.sellers.createIndex({ seller_city: 1 }, { name: "idx_sellers_city" });

db.reviews.createIndex({ order_id: 1 }, { name: "idx_reviews_order" });
db.reviews.createIndex({ review_score: 1 }, { name: "idx_reviews_score" });

print("Indexes MongoDB créés");
