#include "flashdb/core/Common.h"
#include "flashdb/core/StorageEngine.h"
#include "flashdb/sql/QueryExecutor.h"
#include "flashdb/api/FlashDBClient.h"
#include <iostream>
#include <iomanip>
#include <chrono>
#include <random>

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
    
    std::vector<size_t> colWidths;
    for (const auto& col : result.columns) {
        colWidths.push_back(col.name.size());
    }
    
    for (const auto& row : result.rows) {
        for (size_t i = 0; i < row.size() && i < colWidths.size(); ++i) {
            size_t len = row[i].toString().size();
            if (len > colWidths[i]) {
                colWidths[i] = len;
            }
        }
    }
    
    for (size_t i = 0; i < result.columns.size(); ++i) {
        if (i > 0) std::cout << " | ";
        std::cout << std::left << std::setw(static_cast<int>(colWidths[i])) 
                  << result.columns[i].name;
    }
    std::cout << "\n";
    
    for (size_t i = 0; i < colWidths.size(); ++i) {
        if (i > 0) std::cout << "-+-";
        for (size_t j = 0; j < colWidths[i]; ++j) {
            std::cout << "-";
        }
    }
    std::cout << "\n";
    
    for (const auto& row : result.rows) {
        for (size_t i = 0; i < row.size() && i < colWidths.size(); ++i) {
            if (i > 0) std::cout << " | ";
            std::cout << std::left << std::setw(static_cast<int>(colWidths[i]))
                      << row[i].toString();
        }
        std::cout << "\n";
    }
    
    std::cout << "\n" << result.rowCount << " rows in set (" 
              << result.executionTimeMs << " ms)\n\n";
}

int main() {
    std::cout << "===============================================\n";
    std::cout << "  FlashDB Real-time Analytics Demo\n";
    std::cout << "===============================================\n\n";
    
    std::cout << "Initializing FlashDB Columnar Storage...\n";
    
    LocalClient client;
    
    std::cout << "\nCreating sales analytics schema...\n";
    
    TableSchema salesSchema("sales");
    salesSchema.columns.emplace_back("sale_id", DataType::INT64, false);
    salesSchema.columns.emplace_back("product_id", DataType::INT32, true);
    salesSchema.columns.emplace_back("product_name", DataType::STRING, true);
    salesSchema.columns.emplace_back("category", DataType::STRING, true);
    salesSchema.columns.emplace_back("region", DataType::STRING, true);
    salesSchema.columns.emplace_back("quantity", DataType::INT32, true);
    salesSchema.columns.emplace_back("unit_price", DataType::FLOAT64, true);
    salesSchema.columns.emplace_back("total_amount", DataType::FLOAT64, true);
    salesSchema.columns.emplace_back("discount", DataType::FLOAT64, true);
    salesSchema.columns.emplace_back("customer_id", DataType::INT32, true);
    salesSchema.columns.emplace_back("salesperson", DataType::STRING, true);
    salesSchema.columns.emplace_back("sale_date", DataType::DATETIME, true);
    
    client.createTable(salesSchema);
    
    std::cout << "Generating 100,000 sample sales records...\n";
    
    std::random_device rd;
    std::mt19937 gen(rd());
    std::uniform_int_distribution<> productDist(1, 50);
    std::uniform_int_distribution<> quantityDist(1, 20);
    std::uniform_real_distribution<> priceDist(10.0, 500.0);
    std::uniform_real_distribution<> discountDist(0.0, 0.3);
    std::uniform_int_distribution<> customerDist(1, 1000);
    std::uniform_int_distribution<> dayDist(1, 30);
    
    Vector<String> products = {
        "Laptop Pro", "Smartphone X", "Tablet Air", "Desktop PC", "Monitor 27\"",
        "Wireless Headphones", "Bluetooth Speaker", "Gaming Mouse", "Mechanical Keyboard",
        "USB-C Hub", "External SSD", "Webcam HD", "Router WiFi 6", "Smart Watch",
        "VR Headset", "Drone Camera", "Action Camera", "Portable Charger", "Printer Laser"
    };
    
    Vector<String> categories = {
        "Electronics", "Computers", "Audio", "Peripherals", "Storage",
        "Networking", "Wearables", "Photography"
    };
    
    Vector<String> regions = {
        "North America", "Europe", "Asia Pacific", "Latin America", "Middle East", "Africa"
    };
    
    Vector<String> salespeople = {
        "Alice Johnson", "Bob Smith", "Carol Williams", "David Brown", "Emma Davis",
        "Frank Miller", "Grace Wilson", "Henry Moore", "Ivy Taylor", "Jack Anderson"
    };
    
    Vector<Row> batch;
    const size_t batchSize = 10000;
    
    Timer totalTimer;
    
    for (i64 i = 0; i < 100000; ++i) {
        Row row;
        
        i32 productIdx = static_cast<i32>(i % products.size());
        f64 price = priceDist(gen);
        i32 qty = quantityDist(gen);
        f64 discount = discountDist(gen);
        f64 total = price * qty * (1.0 - discount);
        
        row.emplace_back(i);
        row.emplace_back(static_cast<i32>(productDist(gen)));
        row.emplace_back(products[static_cast<size_t>(productIdx)]);
        row.emplace_back(categories[static_cast<size_t>(productIdx % categories.size())]);
        row.emplace_back(regions[static_cast<size_t>(i % regions.size())]);
        row.emplace_back(qty);
        row.emplace_back(price);
        row.emplace_back(total);
        row.emplace_back(discount);
        row.emplace_back(static_cast<i32>(customerDist(gen)));
        row.emplace_back(salespeople[static_cast<size_t>(i % salespeople.size())]);
        
        DateTime dt(
            2024,
            static_cast<u8>(1 + (i % 12)),
            static_cast<u8>(dayDist(gen)),
            static_cast<u8>(i % 24),
            static_cast<u8>(i % 60),
            static_cast<u8>(0)
        );
        row.emplace_back(dt);
        
        batch.push_back(row);
        
        if (batch.size() >= batchSize) {
            Timer batchTimer;
            client.insertBatch("sales", batch);
            batch.clear();
            std::cout << "  Inserted " << (i + 1) << " records... (" 
                      << batchTimer.elapsedMilliseconds() << " ms for batch)\n";
        }
    }
    
    if (!batch.empty()) {
        client.insertBatch("sales", batch);
    }
    
    std::cout << "\nTotal data insertion time: " << totalTimer.elapsedSeconds() << " seconds\n";
    
    std::cout << "\n===============================================\n";
    std::cout << "  Running Analytics Queries\n";
    std::cout << "===============================================\n\n";
    
    std::cout << "=== Query 1: Total Sales by Region ===\n";
    Timer t1;
    auto r1 = client.execute(
        "SELECT region, "
        "       COUNT(*) AS transactions, "
        "       SUM(quantity) AS total_units, "
        "       SUM(total_amount) AS total_revenue, "
        "       AVG(total_amount) AS avg_order_value "
        "FROM sales "
        "GROUP BY region "
        "ORDER BY total_revenue DESC"
    );
    printQueryResult(r1);
    std::cout << "Query time: " << t1.elapsedMilliseconds() << " ms\n\n";
    
    std::cout << "=== Query 2: Top Selling Products ===\n";
    Timer t2;
    auto r2 = client.execute(
        "SELECT product_name, "
        "       category, "
        "       SUM(quantity) AS units_sold, "
        "       SUM(total_amount) AS revenue "
        "FROM sales "
        "GROUP BY product_name, category "
        "ORDER BY revenue DESC "
        "LIMIT 10"
    );
    printQueryResult(r2);
    std::cout << "Query time: " << t2.elapsedMilliseconds() << " ms\n\n";
    
    std::cout << "=== Query 3: Salesperson Performance ===\n";
    Timer t3;
    auto r3 = client.execute(
        "SELECT salesperson, "
        "       COUNT(*) AS deals_closed, "
        "       SUM(total_amount) AS total_sales, "
        "       AVG(total_amount) AS avg_deal_value "
        "FROM sales "
        "GROUP BY salesperson "
        "ORDER BY total_sales DESC"
    );
    printQueryResult(r3);
    std::cout << "Query time: " << t3.elapsedMilliseconds() << " ms\n\n";
    
    std::cout << "=== Query 4: Category Analysis ===\n";
    Timer t4;
    auto r4 = client.execute(
        "SELECT category, "
        "       COUNT(*) AS product_count, "
        "       SUM(quantity) AS units_sold, "
        "       SUM(total_amount) AS total_revenue, "
        "       AVG(unit_price) AS avg_price, "
        "       AVG(discount) AS avg_discount_rate "
        "FROM sales "
        "GROUP BY category "
        "ORDER BY total_revenue DESC"
    );
    printQueryResult(r4);
    std::cout << "Query time: " << t4.elapsedMilliseconds() << " ms\n\n";
    
    std::cout << "=== Query 5: High-Value Transactions ===\n";
    Timer t5;
    auto r5 = client.execute(
        "SELECT product_name, "
        "       region, "
        "       quantity, "
        "       unit_price, "
        "       total_amount, "
        "       salesperson "
        "FROM sales "
        "WHERE total_amount > 5000 "
        "ORDER BY total_amount DESC "
        "LIMIT 5"
    );
    printQueryResult(r5);
    std::cout << "Query time: " << t5.elapsedMilliseconds() << " ms\n\n";
    
    std::cout << "=== Query 6: Summary Statistics ===\n";
    Timer t6;
    auto r6 = client.execute(
        "SELECT COUNT(*) AS total_transactions, "
        "       SUM(quantity) AS total_units_sold, "
        "       SUM(total_amount) AS total_revenue, "
        "       AVG(total_amount) AS avg_transaction_value, "
        "       MIN(total_amount) AS min_transaction, "
        "       MAX(total_amount) AS max_transaction, "
        "       AVG(discount) AS avg_discount "
        "FROM sales"
    );
    printQueryResult(r6);
    std::cout << "Query time: " << t6.elapsedMilliseconds() << " ms\n\n";
    
    std::cout << "===============================================\n";
    std::cout << "  Analytics Demo Complete\n";
    std::cout << "===============================================\n";
    std::cout << "\nTotal execution time: " << totalTimer.elapsedSeconds() << " seconds\n";
    std::cout << "Average query time: " 
              << (t1.elapsedMilliseconds() + t2.elapsedMilliseconds() + 
                  t3.elapsedMilliseconds() + t4.elapsedMilliseconds() + 
                  t5.elapsedMilliseconds() + t6.elapsedMilliseconds()) / 6 
              << " ms\n\n";
    
    std::cout << "FlashDB Columnar Storage - Optimized for Real-time Analytics!\n";
    
    return 0;
}
