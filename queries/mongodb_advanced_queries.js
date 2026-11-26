// 10 agrégations MongoDB avancées — équivalent mongosh de src/mongodb/aggregations.py
// Usage: mongosh "mongodb://admin:admin@localhost:27018/?authSource=admin" --file queries/mongodb_advanced_queries.js
// MONGO_PORT peut differir : utiliser la valeur de .env (27018 dans cet environnement).
db = db.getSiblingDB("ecommerce_analytics");

print("1. Chiffre d'affaires par mois");
printjson(db.orders.aggregate([
  { $match: { order_status: "delivered" } },
  { $group: { _id: { $dateToString: { format: "%Y-%m", date: "$order_purchase_timestamp" } }, revenue: { $sum: "$total_order_value" }, orders: { $sum: 1 } } },
  { $project: { _id: 0, month: "$_id", revenue: { $round: ["$revenue", 2] }, orders: 1 } },
  { $sort: { month: 1 } }
]).toArray());

print("2. Top 10 catégories");
printjson(db.orders.aggregate([
  { $match: { order_status: "delivered" } },
  { $unwind: "$products" },
  { $group: { _id: "$products.product_category", revenue: { $sum: "$products.price" }, items_sold: { $sum: 1 } } },
  { $project: { _id: 0, category: "$_id", revenue: { $round: ["$revenue", 2] }, items_sold: 1 } },
  { $sort: { revenue: -1 } }, { $limit: 10 }
]).toArray());

print("3. Commandes par état");
printjson(db.orders.aggregate([
  { $match: { customer_state: { $nin: ["", null] } } },
  { $group: { _id: "$customer_state", orders: { $sum: 1 }, revenue: { $sum: "$total_order_value" }, customers: { $addToSet: "$customer_id" } } },
  { $project: { _id: 0, state: "$_id", orders: 1, revenue: { $round: ["$revenue", 2] }, customers: { $size: "$customers" } } },
  { $sort: { orders: -1 } }
]).toArray());

print("4. Panier moyen");
printjson(db.orders.aggregate([
  { $group: { _id: null, avg_order_value: { $avg: "$total_order_value" }, min_order_value: { $min: "$total_order_value" }, max_order_value: { $max: "$total_order_value" }, orders: { $sum: 1 } } },
  { $project: { _id: 0, avg_order_value: { $round: ["$avg_order_value", 2] }, min_order_value: { $round: ["$min_order_value", 2] }, max_order_value: { $round: ["$max_order_value", 2] }, orders: 1 } }
]).toArray());

print("5. Moyens de paiement");
printjson(db.orders.aggregate([
  { $unwind: "$payment_information" },
  { $group: { _id: "$payment_information.payment_type", payments: { $sum: 1 }, total_value: { $sum: "$payment_information.payment_value" } } },
  { $project: { _id: 0, payment_type: "$_id", payments: 1, total_value: { $round: ["$total_value", 2] } } },
  { $sort: { payments: -1 } }
]).toArray());

print("6. Performance des vendeurs");
printjson(db.orders.aggregate([
  { $match: { order_status: "delivered" } },
  { $unwind: "$products" },
  { $group: { _id: "$products.seller_id", revenue: { $sum: "$products.price" }, order_ids: { $addToSet: "$order_id" } } },
  { $addFields: { orders: { $size: "$order_ids" } } },
  { $lookup: { from: "sellers", localField: "_id", foreignField: "seller_id", as: "seller_info" } },
  { $unwind: { path: "$seller_info", preserveNullAndEmptyArrays: true } },
  { $addFields: { seller_state: "$seller_info.seller_state", seller_city: "$seller_info.seller_city" } },
  { $project: { _id: 0, seller_id: "$_id", seller_state: 1, seller_city: 1, orders: 1, revenue: { $round: ["$revenue", 2] } } },
  { $sort: { revenue: -1 } }, { $limit: 10 }
]).toArray());

print("7. Retards de livraison");
printjson(db.orders.aggregate([
  { $match: { delivery_delay_days: { $ne: null } } },
  { $addFields: { delay_bucket_value: { $ifNull: ["$delivery_delay_days", 0] } } },
  { $bucket: { groupBy: "$delay_bucket_value", boundaries: [-10000, -100, -8, -1, 0, 3, 7, 15, 31, 90, 10000], default: "90+ days", output: { orders: { $sum: 1 }, avg_delay_days: { $avg: "$delay_bucket_value" } } } },
  { $project: { _id: 0, delay_range: { $switch: {
      branches: [
        { case: { $eq: ["$_id", -10000] }, then: "< -100 days" },
        { case: { $eq: ["$_id", -100] }, then: "-100 to -9 days" },
        { case: { $eq: ["$_id", -8] }, then: "-8 to -2 days" },
        { case: { $eq: ["$_id", -1] }, then: "-1 day" },
        { case: { $eq: ["$_id", 0] }, then: "0 to 2 days" },
        { case: { $eq: ["$_id", 3] }, then: "3 to 6 days" },
        { case: { $eq: ["$_id", 7] }, then: "7 to 14 days" },
        { case: { $eq: ["$_id", 15] }, then: "15 to 30 days" },
        { case: { $eq: ["$_id", 31] }, then: "31 to 89 days" },
        { case: { $in: ["$_id", [90, 10000, "90+ days"]] }, then: "90+ days" }
      ],
      default: "90+ days"
    } }, orders: 1, avg_delay_days: { $round: ["$avg_delay_days", 2] } } },
  { $sort: { orders: -1 } }
]).toArray());

print("8. Distribution des avis");
printjson(db.orders.aggregate([
  { $match: { review_score: { $ne: null } } },
  { $group: { _id: "$review_score", reviews: { $sum: 1 } } },
  { $project: { _id: 0, score: "$_id", reviews: 1 } },
  { $sort: { score: 1 } }
]).toArray());

print("9. Clients les plus importants");
printjson(db.orders.aggregate([
  { $match: { order_status: "delivered" } },
  { $group: { _id: "$customer_unique_id", orders: { $sum: 1 }, lifetime_value: { $sum: "$total_order_value" }, states: { $addToSet: "$customer_state" } } },
  { $addFields: { states_count: { $size: "$states" } } },
  { $project: { _id: 0, customer_unique_id: "$_id", orders: 1, states_count: 1, lifetime_value: { $round: ["$lifetime_value", 2] } } },
  { $sort: { lifetime_value: -1 } }, { $limit: 10 }
]).toArray());

print("10. Evolution CA et commandes ($facet)");
printjson(db.orders.aggregate([
  { $facet: {
    monthly: [
      { $group: { _id: { $dateToString: { format: "%Y-%m", date: "$order_purchase_timestamp" } }, revenue: { $sum: "$total_order_value" }, orders: { $sum: 1 } } },
      { $project: { _id: 0, month: "$_id", revenue: { $round: ["$revenue", 2] }, orders: 1 } },
      { $sort: { month: 1 } }
    ],
    by_status: [
      { $group: { _id: "$order_status", orders: { $sum: 1 } } },
      { $project: { _id: 0, status: "$_id", orders: 1 } },
      { $sort: { orders: -1 } }
    ],
    summary: [
      { $group: { _id: null, avg_order_value: { $avg: "$total_order_value" }, total_orders: { $sum: 1 } } },
      { $project: { _id: 0, avg_order_value: { $round: ["$avg_order_value", 2] }, total_orders: 1 } }
    ]
  } }
]).toArray());
