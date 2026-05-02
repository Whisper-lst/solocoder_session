#include "flashdb/core/Common.h"
#include "flashdb/core/StorageEngine.h"
#include "flashdb/sql/QueryExecutor.h"
#include "flashdb/api/FlashDBClient.h"
#include <iostream>
#include <string>
#include <iomanip>

using namespace flashdb;

void printHelp() {
    std::cout << "FlashDB CLI - Interactive SQL Shell\n\n";
    std::cout << "Commands:\n";
    std::cout << "  \\h, \\help          Show this help\n";
    std::cout << "  \\q, \\quit          Exit the program\n";
    std::cout << "  \\c, \\clear         Clear screen\n";
    std::cout << "  \\d, \\databases     List all databases\n";
    std::cout << "  \\t, \\tables        List all tables\n";
    std::cout << "  \\s, \\status        Show database status\n";
    std::cout << "  \\u <db>            Use database\n";
    std::cout << "  \\desc <table>      Describe table structure\n";
    std::cout << "  \\e                 Edit last query\n";
    std::cout << "  \\g                 Execute last query\n";
    std::cout << "  \\p                 Print last query\n";
    std::cout << "\n";
    std::cout << "SQL queries must end with semicolon (;)\n";
    std::cout << "\n";
}

void printWelcome() {
    std::cout << R"(
   _____ _           _     _____  ____  
  |  ___| | __ _ ___| |__ | ____||  _ \ 
  | |_  | |/ _` / __| '_ \|  _|  | |_) |
  |  _| | | (_| \__ \ | | | |___ |  _ < 
  |_|   |_|\__,_|___/_| |_|_____||_| \_\
                                          
)";
    std::cout << "FlashDB CLI v1.0.0\n";
    std::cout << "Type \\h for help, \\q to quit\n\n";
}

int main(int argc, char* argv[]) {
    printWelcome();
    
    QueryExecutor executor;
    String lastQuery;
    
    std::cout << "Connected to default database\n\n";
    
    while (true) {
        auto currentDb = StorageEngine::instance().currentDatabase();
        std::cout << "flashdb [" << (currentDb.value_or("default")) << "]> ";
        
        std::string line;
        if (!std::getline(std::cin, line)) {
            break;
        }
        
        if (line.empty()) {
            continue;
        }
        
        if (line[0] == '\\') {
            std::string cmd = line.substr(1);
            
            if (cmd == "h" || cmd == "help") {
                printHelp();
            } else if (cmd == "q" || cmd == "quit" || cmd == "exit") {
                std::cout << "Bye!\n";
                break;
            } else if (cmd == "c" || cmd == "clear") {
#ifdef _WIN32
                system("cls");
#else
                system("clear");
#endif
                printWelcome();
            } else if (cmd == "d" || cmd == "databases") {
                QueryResult result = executor.execute("SHOW DATABASES");
                if (result.success) {
                    std::cout << "\n  Databases\n";
                    std::cout << "  ---------\n";
                    for (const auto& row : result.rows) {
                        if (!row.empty()) {
                            std::cout << "  " << row[0].toString() << "\n";
                        }
                    }
                    std::cout << "\n";
                }
            } else if (cmd == "t" || cmd == "tables") {
                QueryResult result = executor.execute("SHOW TABLES");
                if (result.success) {
                    std::cout << "\n  Tables\n";
                    std::cout << "  ------\n";
                    for (const auto& row : result.rows) {
                        if (!row.empty()) {
                            std::cout << "  " << row[0].toString() << "\n";
                        }
                    }
                    std::cout << "\n";
                }
            } else if (cmd == "s" || cmd == "status") {
                auto stats = StorageEngine::instance().getStats();
                std::cout << "\n  Database Status\n";
                std::cout << "  ---------------\n";
                std::cout << "  Tables:      " << stats.tableCount << "\n";
                std::cout << "  Total Rows:  " << stats.totalRowCount << "\n";
                std::cout << "  Total Bytes: " << stats.totalBytes << "\n";
                std::cout << "  Queries:     " << stats.queryCount << "\n";
                std::cout << "  Inserts:     " << stats.insertCount << "\n";
                std::cout << "\n";
            } else if (cmd.substr(0, 2) == "u ") {
                std::string dbName = cmd.substr(2);
                size_t start = dbName.find_first_not_of(" \t");
                if (start != std::string::npos) {
                    dbName = dbName.substr(start);
                }
                QueryResult result = executor.execute("USE " + dbName);
                if (result.success) {
                    std::cout << "Database changed to '" << dbName << "'\n";
                } else {
                    std::cerr << "Error: " << result.errorMessage << "\n";
                }
            } else if (cmd.substr(0, 5) == "desc ") {
                std::string tableName = cmd.substr(5);
                size_t start = tableName.find_first_not_of(" \t");
                if (start != std::string::npos) {
                    tableName = tableName.substr(start);
                }
                QueryResult result = executor.execute("SHOW COLUMNS FROM " + tableName);
                if (result.success && !result.rows.empty()) {
                    std::cout << "\n";
                    std::cout << std::setw(15) << "Field" 
                              << std::setw(15) << "Type" 
                              << std::setw(8) << "Null" 
                              << std::setw(8) << "Key" << "\n";
                    std::cout << std::string(50, '-') << "\n";
                    for (const auto& row : result.rows) {
                        if (row.size() >= 4) {
                            std::cout << std::setw(15) << row[0].toString()
                                      << std::setw(15) << row[1].toString()
                                      << std::setw(8) << row[2].toString()
                                      << std::setw(8) << row[3].toString() << "\n";
                        }
                    }
                    std::cout << "\n";
                } else {
                    std::cerr << "Table '" << tableName << "' not found\n";
                }
            } else if (cmd == "p" || cmd == "print") {
                if (!lastQuery.empty()) {
                    std::cout << lastQuery << "\n";
                } else {
                    std::cout << "No query stored\n";
                }
            } else if (cmd == "g" || cmd == "go") {
                if (!lastQuery.empty()) {
                    Timer timer;
                    QueryResult result = executor.execute(lastQuery);
                    u64 elapsed = timer.elapsedMilliseconds();
                    
                    if (!result.success) {
                        std::cerr << "Error: " << result.errorMessage << "\n";
                    } else {
                        if (!result.message.empty()) {
                            std::cout << result.message << "\n";
                        }
                        if (!result.rows.empty()) {
                            std::cout << result.rowCount << " rows in set (" 
                                      << elapsed << " ms)\n";
                        }
                    }
                } else {
                    std::cout << "No query to execute\n";
                }
            } else {
                std::cout << "Unknown command: " << cmd << "\n";
                std::cout << "Type \\h for help\n";
            }
            
            continue;
        }
        
        std::string fullQuery = line;
        while (!fullQuery.empty() && fullQuery.back() != ';' && std::cin) {
            std::cout << "       > ";
            std::string nextLine;
            if (std::getline(std::cin, nextLine)) {
                fullQuery += "\n" + nextLine;
            }
        }
        
        if (!fullQuery.empty() && fullQuery.back() == ';') {
            fullQuery.pop_back();
        }
        
        if (fullQuery.empty()) {
            continue;
        }
        
        lastQuery = fullQuery;
        
        Timer timer;
        QueryResult result = executor.execute(fullQuery);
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
    
    return 0;
}
