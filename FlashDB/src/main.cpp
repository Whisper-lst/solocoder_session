#include "flashdb/core/Common.h"
#include "flashdb/core/StorageEngine.h"
#include "flashdb/sql/QueryExecutor.h"
#include "flashdb/server/HTTPServer.h"
#include "flashdb/api/FlashDBClient.h"
#include <iostream>
#include <string>
#include <thread>
#include <chrono>

using namespace flashdb;

void printBanner() {
    std::cout << R"(
   _____ _           _     _____  ____  
  |  ___| | __ _ ___| |__ | ____||  _ \ 
  | |_  | |/ _` / __| '_ \|  _|  | |_) |
  |  _| | | (_| \__ \ | | | |___ |  _ < 
  |_|   |_|\__,_|___/_| |_|_____||_| \_\
                                          
)";
    std::cout << "FlashDB - Real-time Columnar Analytical Database\n";
    std::cout << "Version 1.0.0\n\n";
}

void initializeSampleData() {
    auto& storage = StorageEngine::instance();
    
    TableSchema salesSchema("sales");
    salesSchema.columns.emplace_back("id", DataType::INT64, false);
    salesSchema.columns.emplace_back("product", DataType::STRING, true);
    salesSchema.columns.emplace_back("category", DataType::STRING, true);
    salesSchema.columns.emplace_back("quantity", DataType::INT32, true);
    salesSchema.columns.emplace_back("price", DataType::FLOAT64, true);
    salesSchema.columns.emplace_back("total", DataType::FLOAT64, true);
    salesSchema.columns.emplace_back("sale_date", DataType::DATETIME, true);
    salesSchema.columns.emplace_back("region", DataType::STRING, true);
    storage.createTable(salesSchema);
    
    Vector<Row> salesData;
    
    auto now = std::chrono::system_clock::now();
    auto time_t = std::chrono::system_clock::to_time_t(now);
    std::tm tm;
#ifdef _WIN32
    localtime_s(&tm, &time_t);
#else
    localtime_r(&time_t, &tm);
#endif
    
    Vector<String> products = {"Laptop", "Smartphone", "Tablet", "Monitor", "Keyboard", 
                                "Mouse", "Headphones", "Camera", "Printer", "Router"};
    Vector<String> categories = {"Electronics", "Computers", "Audio", "Photography", "Networking"};
    Vector<String> regions = {"North", "South", "East", "West", "Central"};
    
    for (i64 i = 0; i < 1000; ++i) {
        Row row;
        row.reserve(8);
        
        row.emplace_back(i);
        row.emplace_back(products[static_cast<size_t>(i % products.size())]);
        row.emplace_back(categories[static_cast<size_t>(i % categories.size())]);
        row.emplace_back(static_cast<i32>((i % 100) + 1));
        
        f64 price = 100.0 + (i % 1000) * 0.5;
        row.emplace_back(price);
        
        i32 qty = static_cast<i32>((i % 100) + 1);
        row.emplace_back(price * qty);
        
        DateTime dt(
            tm.tm_year + 1900,
            static_cast<u8>(tm.tm_mon + 1),
            static_cast<u8>((tm.tm_mday + static_cast<i32>(i)) % 28 + 1),
            static_cast<u8>((tm.tm_hour + static_cast<i32>(i)) % 24),
            static_cast<u8>((tm.tm_min + static_cast<i32>(i)) % 60),
            static_cast<u8>(tm.tm_sec)
        );
        row.emplace_back(dt);
        
        row.emplace_back(regions[static_cast<size_t>(i % regions.size())]);
        
        salesData.push_back(row);
    }
    
    storage.insertBatch("sales", salesData);
    std::cout << "Loaded " << salesData.size() << " sample records into 'sales' table\n";
    
    TableSchema usersSchema("users");
    usersSchema.columns.emplace_back("id", DataType::INT64, false);
    usersSchema.columns.emplace_back("name", DataType::STRING, true);
    usersSchema.columns.emplace_back("email", DataType::STRING, true);
    usersSchema.columns.emplace_back("age", DataType::INT32, true);
    usersSchema.columns.emplace_back("active", DataType::BOOLEAN, true);
    usersSchema.columns.emplace_back("created_at", DataType::DATETIME, true);
    storage.createTable(usersSchema);
    
    Vector<Row> usersData;
    for (i64 i = 0; i < 100; ++i) {
        Row row;
        row.reserve(6);
        row.emplace_back(i);
        row.emplace_back("User_" + std::to_string(i));
        row.emplace_back("user" + std::to_string(i) + "@example.com");
        row.emplace_back(static_cast<i32>(18 + (i % 50)));
        row.emplace_back((i % 2) == 0);
        
        DateTime dt(
            2020 + static_cast<i32>(i % 5),
            static_cast<u8>(1 + (i % 12)),
            static_cast<u8>(1 + (i % 28))
        );
        row.emplace_back(dt);
        
        usersData.push_back(row);
    }
    storage.insertBatch("users", usersData);
    std::cout << "Loaded " << usersData.size() << " sample records into 'users' table\n";
}

int main(int argc, char* argv[]) {
    printBanner();
    
    u16 port = 8080;
    bool enableHTTP = true;
    bool loadSample = true;
    
    for (int i = 1; i < argc; ++i) {
        std::string arg = argv[i];
        if (arg == "--port" || arg == "-p") {
            if (i + 1 < argc) {
                port = static_cast<u16>(std::stoi(argv[++i]));
            }
        } else if (arg == "--no-http") {
            enableHTTP = false;
        } else if (arg == "--no-sample") {
            loadSample = false;
        } else if (arg == "--help" || arg == "-h") {
            std::cout << "Usage: flashdb_server [options]\n";
            std::cout << "Options:\n";
            std::cout << "  --port, -p <port>   HTTP server port (default: 8080)\n";
            std::cout << "  --no-http           Disable HTTP server\n";
            std::cout << "  --no-sample         Don't load sample data\n";
            std::cout << "  --help, -h          Show this help\n";
            return 0;
        }
    }
    
    if (loadSample) {
        std::cout << "Initializing sample data...\n";
        initializeSampleData();
    }
    
    QueryExecutor executor;
    
    if (enableHTTP) {
        http::APIServer server;
        server.setExecutor(&executor);
        
        std::cout << "\nStarting FlashDB HTTP Server on port " << port << "...\n";
        Status status = server.start(port);
        
        if (!status.ok()) {
            std::cerr << "Failed to start server: " << status.message() << "\n";
            return 1;
        }
        
        std::cout << "Server running at http://localhost:" << port << "\n";
        std::cout << "Web Dashboard: http://localhost:" << port << "/\n";
        std::cout << "API Endpoint: http://localhost:" << port << "/api/query\n";
        std::cout << "\nPress Ctrl+C to stop...\n";
        
        while (server.isRunning()) {
            std::this_thread::sleep_for(std::chrono::seconds(1));
        }
    } else {
        std::cout << "Running in interactive mode (no HTTP server)\n";
        std::cout << "Enter SQL queries (type 'exit' to quit):\n\n";
        
        std::string line;
        while (true) {
            std::cout << "flashdb> ";
            if (!std::getline(std::cin, line)) {
                break;
            }
            
            if (line == "exit" || line == "quit") {
                break;
            }
            
            if (line.empty()) {
                continue;
            }
            
            Timer timer;
            QueryResult result = executor.execute(line);
            u64 elapsed = timer.elapsedMilliseconds();
            
            if (!result.success) {
                std::cerr << "Error: " << result.errorMessage << "\n";
            } else {
                if (!result.message.empty()) {
                    std::cout << result.message << "\n";
                }
                
                if (!result.rows.empty()) {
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
                        std::cout << result.columns[i].name;
                        for (size_t j = result.columns[i].name.size(); j < colWidths[i]; ++j) {
                            std::cout << " ";
                        }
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
                            std::string val = row[i].toString();
                            std::cout << val;
                            for (size_t j = val.size(); j < colWidths[i]; ++j) {
                                std::cout << " ";
                            }
                        }
                        std::cout << "\n";
                    }
                    
                    std::cout << "\n" << result.rowCount << " rows in set (" << elapsed << " ms)\n";
                }
            }
            
            std::cout << "\n";
        }
    }
    
    std::cout << "FlashDB stopped.\n";
    return 0;
}
