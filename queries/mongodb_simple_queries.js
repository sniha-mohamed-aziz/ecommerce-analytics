// 10 requêtes MongoDB simples — équivalent mongosh de src/mongodb/queries.py
// Usage: mongosh "mongodb://admin:admin@localhost:27018/?authSource=admin" --file queries/mongodb_simple_queries.js
// MONGO_PORT peut differir : utiliser la valeur de .env (27018 dans cet environnement).
db = db.getSiblingDB("ecommerce_analytics");

print("1. Dernières commandes");
printjson(db.orders.find({}, { order_id: 1, order_status: 1, order_purchase_timestamp: 1, total_order_value: 1, _id: 0 }).sort({ order_purchase_timestamp: -1 }).limit(5).toArray());

print("2. Commandes livrées");
printjson(db.orders.find({ order_status: "delivered" }, { order_id: 1, total_order_value: 1, _id: 0 }).sort({ order_purchase_timestamp: -1 }).limit(5).toArray());

print("3. Commandes annulées");
printjson(db.orders.find({ order_status: "canceled" }, { order_id: 1, order_purchase_timestamp: 1, _id: 0 }).sort({ order_purchase_timestamp: -1 }).limit(5).toArray());

print("4. Commandes > 500 BRL");
printjson(db.orders.find({ total_order_value: { $gte: 500 } }, { order_id: 1, total_order_value: 1, _id: 0 }).sort({ total_order_value: -1 }).limit(5).toArray());

print("5. Commandes sur une période");
printjson(db.orders.find({ order_purchase_timestamp: { $gte: new Date("2018-01-01"), $lte: new Date("2018-03-31T23:59:59") } }, { order_id: 1, order_purchase_timestamp: 1, _id: 0 }).limit(5).toArray());

print("6. Commandes d'un client");
printjson(db.orders.find({ customer_id: "9ef432eb6251297304e76186b10a928d" }, { order_id: 1, order_purchase_timestamp: 1, _id: 0 }).limit(5).toArray());

print("7. Produits d'une catégorie");
printjson(db.products.find({ product_category_name_english: { $regex: "^furniture_decor$", $options: "i" } }, { product_id: 1, product_category_name_english: 1, _id: 0 }).limit(5).toArray());

print("8. Avis avec note <= 2");
printjson(db.orders.find({ review_score: { $lte: 2 } }, { order_id: 1, review_score: 1, _id: 0 }).sort({ review_score: 1 }).limit(5).toArray());

print("9. Commandes en SP");
printjson(db.orders.find({ customer_state: "SP" }, { order_id: 1, total_order_value: 1, _id: 0 }).sort({ order_purchase_timestamp: -1 }).limit(5).toArray());

print("10. Projection, tri et pagination");
printjson(db.orders.find({ order_status: "delivered" }, { order_id: 1, total_order_value: 1, review_score: 1, _id: 0 }).sort({ total_order_value: -1, order_id: 1 }).skip(0).limit(5).toArray());
