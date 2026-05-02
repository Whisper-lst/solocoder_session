#include "flashdb/core/Common.h"
#include "flashdb/core/StorageEngine.h"
#include "flashdb/sql/QueryExecutor.h"
#include "flashdb/api/FlashDBClient.h"
#include <iostream>
#include <iomanip>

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
    std::cout << "========================================\n";
    std::cout << "  FlashDB Basic Usage Example\n";
    std::cout << "========================================\n\n";
    
    LocalClient client;
    
    std::cout << ">>> Creating 'users' table...\n";
    TableSchema usersSchema("users");
    usersSchema.columns.emplace_back("id", DataType::INT64, false);
    usersSchema.columns.emplace_back("name", DataType::STRING, true);
    usersSchema.columns.emplace_back("email", DataType::STRING, true);
    usersSchema.columns.emplace_back("age", DataType::INT32, true);
    usersSchema.columns.emplace_back("active", DataType::BOOLEAN, true);
    usersSchema.columns.emplace_back("salary", DataType::FLOAT64, true);
    
    Status status = client.createTable(usersSchema);
    if (!status.ok()) {
        std::cerr << "Error creating table: " << status.message() << "\n";
        return 1;
    }
    std::cout << "Table 'users' created successfully.\n\n";
    
    std::cout << ">>> Inserting sample data...\n";
    Vector<Row> users;
    for (i64 i = 0; i < 10; ++i) {
        Row row;
        row.emplace_back(i);
        row.emplace_back("User_" + std::to_string(i));
        row.emplace_back("user" + std::to_string(i) + "@example.com");
        row.emplace_back(static_cast<i32>(20 + (i % 30)));
        row.emplace_back((i % 2) == 0);
        row.emplace_back(50000.0 + (i * 5000));
        users.push_back(row);
    }
    
    status = client.insertBatch("users", users);
    if (!status.ok()) {
        std::cerr << "Error inserting data: " << status.message() << "\n";
        return 1;
    }
    std::cout << "Inserted " << users.size() << " records.\n\n";
    
    std::cout << ">>> Query 1: SELECT * FROM users\n";
    QueryResult result = client.execute("SELECT * FROM users");
    printQueryResult(result);
    
    std::cout << ">>> Query 2: SELECT name, age FROM users WHERE age > 30\n";
    result = client.execute("SELECT name, age FROM users WHERE age > 30");
    printQueryResult(result);
    
    std::cout << ">>> Query 3: SELECT COUNT(*) FROM users\n";
    result = client.execute("SELECT COUNT(*) FROM users");
    printQueryResult(result);
    
    std::cout << ">>> Query 4: SELECT AVG(age) AS avg_age, AVG(salary) AS avg_salary FROM users\n";
    result = client.execute("SELECT AVG(age) AS avg_age, AVG(salary) AS avg_salary FROM users");
    printQueryResult(result);
    
    std::cout << ">>> Query 5: SELECT name, salary FROM users ORDER BY salary DESC LIMIT 5\n";
    result = client.execute("SELECT name, salary FROM users ORDER BY salary DESC LIMIT 5");
    printQueryResult(result);
    
    std::cout << ">>> Query 6: SHOW TABLES\n";
    result = client.execute("SHOW TABLES");
    printQueryResult(result);
    
    std::cout << ">>> Query 7: DESCRIBE users\n";
    result = client.execute("DESCRIBE users");
    printQueryResult(result);
    
    std::cout << "========================================\n";
    std::cout << "  Basic Usage Example Completed\n";
    std::cout << "========================================\n";
    
    return 0;
}
