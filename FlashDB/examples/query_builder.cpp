#include "flashdb/core/Common.h"
#include "flashdb/core/StorageEngine.h"
#include "flashdb/api/FlashDBClient.h"
#include <iostream>

using namespace flashdb;

void printQueryResult(const QueryResult& result) {
    if (!result.success) {
        std::cout << "Error: " << result.errorMessage << "\n";
        return;
    }
    
    if (!result.message.empty()) {
        std::cout << result.message << "\n";
    }
    
    if (result.rows.empty()) {
        return;
    }
    
    std::cout << "\n";
    for (size_t i = 0; i < result.columns.size(); ++i) {
        if (i > 0) std::cout << "\t";
        std::cout << result.columns[i].name;
    }
    std::cout << "\n";
    
    for (const auto& row : result.rows) {
        for (size_t i = 0; i < row.size(); ++i) {
            if (i > 0) std::cout << "\t";
            std::cout << row[i].toString();
        }
        std::cout << "\n";
    }
    std::cout << "\n";
}

int main() {
    std::cout << "========================================\n";
    std::cout << "  FlashDB Query Builder Example\n";
    std::cout << "========================================\n\n";
    
    LocalClient client;
    
    TableSchema productsSchema("products");
    productsSchema.columns.emplace_back("id", DataType::INT64, false);
    productsSchema.columns.emplace_back("name", DataType::STRING, true);
    productsSchema.columns.emplace_back("category", DataType::STRING, true);
    productsSchema.columns.emplace_back("price", DataType::FLOAT64, true);
    productsSchema.columns.emplace_back("stock", DataType::INT32, true);
    productsSchema.columns.emplace_back("rating", DataType::FLOAT64, true);
    productsSchema.columns.emplace_back("active", DataType::BOOLEAN, true);
    
    client.createTable(productsSchema);
    
    Vector<Row> products;
    Vector<String> categories = {"Electronics", "Clothing", "Books", "Home", "Sports"};
    Vector<String> names = {"Laptop", "Phone", "Shirt", "Pants", "Novel", 
                             "Chair", "Ball", "Headphones", "Watch", "Table"};
    
    for (i64 i = 0; i < 20; ++i) {
        Row row;
        row.emplace_back(i);
        row.emplace_back(names[static_cast<size_t>(i % names.size())] + " " + std::to_string(i));
        row.emplace_back(categories[static_cast<size_t>(i % categories.size())]);
        row.emplace_back(10.0 + (i * 15.5));
        row.emplace_back(static_cast<i32>(10 + (i * 5) % 100));
        row.emplace_back(3.0 + (static_cast<f64>(i) / 5.0));
        row.emplace_back((i % 2) == 0);
        products.push_back(row);
    }
    
    client.insertBatch("products", products);
    std::cout << "Created 'products' table with " << products.size() << " records.\n\n";
    
    std::cout << "=== Example 1: Basic Select ===\n";
    QueryBuilder qb1;
    qb1.select({"id", "name", "price"})
        .from("products")
        .limit(10);
    
    std::cout << "SQL: " << qb1.build() << "\n";
    QueryResult result = qb1.execute(client);
    printQueryResult(result);
    
    std::cout << "=== Example 2: With Where Clause ===\n";
    QueryBuilder qb2;
    qb2.select({"name", "category", "price"})
        .from("products")
        .where("price > 100")
        .andWhere("active = true");
    
    std::cout << "SQL: " << qb2.build() << "\n";
    result = qb2.execute(client);
    printQueryResult(result);
    
    std::cout << "=== Example 3: With Order By ===\n";
    QueryBuilder qb3;
    qb3.select({"name", "price", "rating"})
        .from("products")
        .orderBy("rating", false)
        .limit(5);
    
    std::cout << "SQL: " << qb3.build() << "\n";
    result = qb3.execute(client);
    printQueryResult(result);
    
    std::cout << "=== Example 4: Aggregation (SQL directly) ===\n";
    result = client.execute("SELECT category, COUNT(*) as count, AVG(price) as avg_price FROM products GROUP BY category");
    std::cout << "SQL: SELECT category, COUNT(*) as count, AVG(price) as avg_price FROM products GROUP BY category\n";
    printQueryResult(result);
    
    std::cout << "=== Example 5: Complex Query ===\n";
    result = client.execute(
        "SELECT category, "
        "       COUNT(*) as product_count, "
        "       AVG(price) as avg_price, "
        "       MIN(price) as min_price, "
        "       MAX(price) as max_price, "
        "       SUM(stock) as total_stock "
        "FROM products "
        "WHERE price < 200 "
        "GROUP BY category "
        "ORDER BY avg_price DESC"
    );
    printQueryResult(result);
    
    std::cout << "========================================\n";
    std::cout << "  Query Builder Example Completed\n";
    std::cout << "========================================\n";
    
    return 0;
}
