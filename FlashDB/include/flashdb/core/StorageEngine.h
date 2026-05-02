#ifndef FLASHDB_STORAGE_ENGINE_H
#define FLASHDB_STORAGE_ENGINE_H

#include "flashdb/core/Common.h"
#include "flashdb/core/Table.h"
#include <unordered_map>
#include <shared_mutex>

namespace flashdb {

struct DatabaseStats {
    size_t tableCount;
    size_t totalRowCount;
    size_t totalBytes;
    u64 queryCount;
    u64 insertCount;
    u64 updateCount;
    u64 deleteCount;
};

class StorageEngine {
public:
    static StorageEngine& instance() {
        static StorageEngine inst;
        return inst;
    }
    
    Status createDatabase(const String& dbName);
    Status dropDatabase(const String& dbName);
    bool databaseExists(const String& dbName) const;
    Vector<String> listDatabases() const;
    bool selectDatabase(const String& dbName);
    Optional<String> currentDatabase() const;
    
    Status createTable(const String& dbName, const TableSchema& schema);
    Status createTable(const TableSchema& schema);
    
    Status dropTable(const String& dbName, const String& tableName);
    Status dropTable(const String& tableName);
    
    bool tableExists(const String& dbName, const String& tableName) const;
    bool tableExists(const String& tableName) const;
    
    SharedPtr<Table> getTable(const String& dbName, const String& tableName) const;
    SharedPtr<Table> getTable(const String& tableName) const;
    
    Vector<String> listTables(const String& dbName) const;
    Vector<String> listTables() const;
    
    Status insert(const String& dbName, const String& tableName, const Row& row);
    Status insert(const String& tableName, const Row& row);
    
    Status insertBatch(const String& dbName, const String& tableName, const Vector<Row>& rows);
    Status insertBatch(const String& tableName, const Vector<Row>& rows);
    
    void truncateTable(const String& dbName, const String& tableName);
    void truncateTable(const String& tableName);
    
    Status addIndex(const String& dbName, const String& tableName, 
                     const String& indexName, const Vector<String>& colNames);
    Status addIndex(const String& tableName, const String& indexName, 
                     const Vector<String>& colNames);
    
    void removeIndex(const String& dbName, const String& tableName, const String& indexName);
    void removeIndex(const String& tableName, const String& indexName);
    
    DatabaseStats getStats() const;
    void resetStats();
    
    void incrementQueryCount() { ++stats_.queryCount; }
    void incrementInsertCount() { ++stats_.insertCount; }
    void incrementUpdateCount() { ++stats_.updateCount; }
    void incrementDeleteCount() { ++stats_.deleteCount; }

private:
    StorageEngine() : currentDb_("default") {
        databases_["default"] = {};
    }
    
    String currentDb_;
    std::unordered_map<String, std::unordered_map<String, SharedPtr<Table>>> databases_;
    mutable std::shared_mutex mutex_;
    DatabaseStats stats_ = {};
};

}

#endif
