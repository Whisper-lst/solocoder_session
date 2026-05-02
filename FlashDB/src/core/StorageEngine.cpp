#include "flashdb/core/StorageEngine.h"

namespace flashdb {

Status StorageEngine::createDatabase(const String& dbName) {
    std::unique_lock lock(mutex_);
    
    if (databases_.count(dbName)) {
        return Status::AlreadyExists("Database '" + dbName + "' already exists");
    }
    
    databases_[dbName] = {};
    return Status::OK();
}

Status StorageEngine::dropDatabase(const String& dbName) {
    std::unique_lock lock(mutex_);
    
    if (dbName == "default") {
        return Status::InvalidArgument("Cannot drop default database");
    }
    
    auto it = databases_.find(dbName);
    if (it == databases_.end()) {
        return Status::NotFound("Database '" + dbName + "' not found");
    }
    
    if (currentDb_ == dbName) {
        currentDb_ = "default";
    }
    
    databases_.erase(it);
    return Status::OK();
}

bool StorageEngine::databaseExists(const String& dbName) const {
    std::shared_lock lock(mutex_);
    return databases_.count(dbName) > 0;
}

Vector<String> StorageEngine::listDatabases() const {
    std::shared_lock lock(mutex_);
    Vector<String> result;
    for (const auto& [name, _] : databases_) {
        result.push_back(name);
    }
    return result;
}

bool StorageEngine::selectDatabase(const String& dbName) {
    std::shared_lock lock(mutex_);
    if (!databases_.count(dbName)) return false;
    currentDb_ = dbName;
    return true;
}

Optional<String> StorageEngine::currentDatabase() const {
    std::shared_lock lock(mutex_);
    if (databases_.count(currentDb_)) {
        return currentDb_;
    }
    return std::nullopt;
}

Status StorageEngine::createTable(const String& dbName, const TableSchema& schema) {
    std::unique_lock lock(mutex_);
    
    auto dbIt = databases_.find(dbName);
    if (dbIt == databases_.end()) {
        return Status::NotFound("Database '" + dbName + "' not found");
    }
    
    auto& tables = dbIt->second;
    if (tables.count(schema.name)) {
        return Status::AlreadyExists("Table '" + schema.name + "' already exists in database '" + dbName + "'");
    }
    
    tables[schema.name] = std::make_shared<Table>(schema);
    stats_.tableCount++;
    return Status::OK();
}

Status StorageEngine::createTable(const TableSchema& schema) {
    return createTable(currentDb_, schema);
}

Status StorageEngine::dropTable(const String& dbName, const String& tableName) {
    std::unique_lock lock(mutex_);
    
    auto dbIt = databases_.find(dbName);
    if (dbIt == databases_.end()) {
        return Status::NotFound("Database '" + dbName + "' not found");
    }
    
    auto& tables = dbIt->second;
    auto it = tables.find(tableName);
    if (it == tables.end()) {
        return Status::NotFound("Table '" + tableName + "' not found");
    }
    
    stats_.totalRowCount -= it->second->rowCount();
    tables.erase(it);
    stats_.tableCount--;
    return Status::OK();
}

Status StorageEngine::dropTable(const String& tableName) {
    return dropTable(currentDb_, tableName);
}

bool StorageEngine::tableExists(const String& dbName, const String& tableName) const {
    std::shared_lock lock(mutex_);
    
    auto dbIt = databases_.find(dbName);
    if (dbIt == databases_.end()) return false;
    
    return dbIt->second.count(tableName) > 0;
}

bool StorageEngine::tableExists(const String& tableName) const {
    return tableExists(currentDb_, tableName);
}

SharedPtr<Table> StorageEngine::getTable(const String& dbName, const String& tableName) const {
    std::shared_lock lock(mutex_);
    
    auto dbIt = databases_.find(dbName);
    if (dbIt == databases_.end()) return nullptr;
    
    auto& tables = dbIt->second;
    auto it = tables.find(tableName);
    if (it == tables.end()) return nullptr;
    
    return it->second;
}

SharedPtr<Table> StorageEngine::getTable(const String& tableName) const {
    return getTable(currentDb_, tableName);
}

Vector<String> StorageEngine::listTables(const String& dbName) const {
    std::shared_lock lock(mutex_);
    
    Vector<String> result;
    auto dbIt = databases_.find(dbName);
    if (dbIt != databases_.end()) {
        for (const auto& [name, _] : dbIt->second) {
            result.push_back(name);
        }
    }
    return result;
}

Vector<String> StorageEngine::listTables() const {
    return listTables(currentDb_);
}

Status StorageEngine::insert(const String& dbName, const String& tableName, const Row& row) {
    auto table = getTable(dbName, tableName);
    if (!table) {
        return Status::NotFound("Table '" + tableName + "' not found");
    }
    
    auto status = table->insertRow(row);
    if (status.ok()) {
        stats_.totalRowCount++;
        stats_.insertCount++;
    }
    return status;
}

Status StorageEngine::insert(const String& tableName, const Row& row) {
    return insert(currentDb_, tableName, row);
}

Status StorageEngine::insertBatch(const String& dbName, const String& tableName, const Vector<Row>& rows) {
    if (rows.empty()) return Status::OK();
    
    auto table = getTable(dbName, tableName);
    if (!table) {
        return Status::NotFound("Table '" + tableName + "' not found");
    }
    
    auto status = table->insertRows(rows);
    if (status.ok()) {
        stats_.totalRowCount += rows.size();
        stats_.insertCount += rows.size();
    }
    return status;
}

Status StorageEngine::insertBatch(const String& tableName, const Vector<Row>& rows) {
    return insertBatch(currentDb_, tableName, rows);
}

void StorageEngine::truncateTable(const String& dbName, const String& tableName) {
    auto table = getTable(dbName, tableName);
    if (table) {
        stats_.totalRowCount -= table->rowCount();
        table->truncate();
    }
}

void StorageEngine::truncateTable(const String& tableName) {
    truncateTable(currentDb_, tableName);
}

Status StorageEngine::addIndex(const String& dbName, const String& tableName, 
                                 const String& indexName, const Vector<String>& colNames) {
    auto table = getTable(dbName, tableName);
    if (!table) {
        return Status::NotFound("Table '" + tableName + "' not found");
    }
    return table->addIndex(indexName, colNames);
}

Status StorageEngine::addIndex(const String& tableName, const String& indexName, 
                                 const Vector<String>& colNames) {
    return addIndex(currentDb_, tableName, indexName, colNames);
}

void StorageEngine::removeIndex(const String& dbName, const String& tableName, const String& indexName) {
    auto table = getTable(dbName, tableName);
    if (table) {
        table->removeIndex(indexName);
    }
}

void StorageEngine::removeIndex(const String& tableName, const String& indexName) {
    removeIndex(currentDb_, tableName, indexName);
}

DatabaseStats StorageEngine::getStats() const {
    std::shared_lock lock(mutex_);
    DatabaseStats stats = stats_;
    
    size_t totalBytes = 0;
    size_t totalRows = 0;
    size_t tableCount = 0;
    
    for (const auto& [dbName, tables] : databases_) {
        for (const auto& [tableName, table] : tables) {
            tableCount++;
            totalRows += table->rowCount();
            for (size_t i = 0; i < table->columnCount(); ++i) {
                auto col = table->getColumn(i);
                if (col) {
                    totalBytes += col->byteSize();
                }
            }
        }
    }
    
    stats.tableCount = tableCount;
    stats.totalRowCount = totalRows;
    stats.totalBytes = totalBytes;
    
    return stats;
}

void StorageEngine::resetStats() {
    std::unique_lock lock(mutex_);
    stats_ = {};
}

}
