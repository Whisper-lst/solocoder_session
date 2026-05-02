#include "flashdb/api/FlashDBClient.h"
#include <sstream>
#include <algorithm>

namespace flashdb {

TransactionManager& TransactionManager::instance() {
    static TransactionManager inst;
    return inst;
}

Status TransactionManager::beginTransaction() {
    std::lock_guard<std::mutex> lock(mutex_);
    
    if (inTransaction_) {
        return Status::Error("Transaction already in progress");
    }
    
    undoLog_.clear();
    savepoints_.clear();
    inTransaction_ = true;
    
    return Status::OK();
}

Status TransactionManager::commit() {
    std::lock_guard<std::mutex> lock(mutex_);
    
    if (!inTransaction_) {
        return Status::Error("No transaction in progress");
    }
    
    undoLog_.clear();
    savepoints_.clear();
    inTransaction_ = false;
    
    return Status::OK();
}

Status TransactionManager::rollback() {
    std::lock_guard<std::mutex> lock(mutex_);
    
    if (!inTransaction_) {
        return Status::Error("No transaction in progress");
    }
    
    Status status = performRollback(undoLog_, undoLog_.size(), 0);
    if (!status.ok()) return status;
    
    undoLog_.clear();
    savepoints_.clear();
    inTransaction_ = false;
    
    return Status::OK();
}

Status TransactionManager::savepoint(const String& name) {
    std::lock_guard<std::mutex> lock(mutex_);
    
    if (!inTransaction_) {
        return Status::Error("No transaction in progress");
    }
    
    savepoints_[name] = undoLog_.size();
    return Status::OK();
}

Status TransactionManager::rollbackTo(const String& name) {
    std::lock_guard<std::mutex> lock(mutex_);
    
    if (!inTransaction_) {
        return Status::Error("No transaction in progress");
    }
    
    auto it = savepoints_.find(name);
    if (it == savepoints_.end()) {
        return Status::NotFound("Savepoint '" + name + "' not found");
    }
    
    size_t targetIndex = it->second;
    
    Status status = performRollback(undoLog_, undoLog_.size(), targetIndex);
    if (!status.ok()) return status;
    
    undoLog_.resize(targetIndex);
    
    Vector<String> toRemove;
    for (const auto& [spName, idx] : savepoints_) {
        if (idx > targetIndex) {
            toRemove.push_back(spName);
        }
    }
    for (const auto& n : toRemove) {
        savepoints_.erase(n);
    }
    
    return Status::OK();
}

bool TransactionManager::isInTransaction() const {
    std::lock_guard<std::mutex> lock(mutex_);
    return inTransaction_;
}

void TransactionManager::logInsert(const String& dbName, const String& tableName,
                                     const Row& row, size_t rowIndex) {
    std::lock_guard<std::mutex> lock(mutex_);
    if (!inTransaction_) return;
    
    TransactionLogEntry entry;
    entry.type = TransactionLogType::INSERT;
    entry.dbName = dbName;
    entry.tableName = tableName;
    entry.row = row;
    entry.rowIndex = rowIndex;
    
    undoLog_.push_back(entry);
}

void TransactionManager::logCreateTable(const String& dbName, const TableSchema& schema) {
    std::lock_guard<std::mutex> lock(mutex_);
    if (!inTransaction_) return;
    
    TransactionLogEntry entry;
    entry.type = TransactionLogType::CREATE_TABLE;
    entry.dbName = dbName;
    entry.schema = schema;
    
    undoLog_.push_back(entry);
}

void TransactionManager::logDropTable(const String& dbName, const String& tableName,
                                        SharedPtr<Table> snapshot) {
    std::lock_guard<std::mutex> lock(mutex_);
    if (!inTransaction_) return;
    
    TransactionLogEntry entry;
    entry.type = TransactionLogType::DROP_TABLE;
    entry.dbName = dbName;
    entry.tableName = tableName;
    entry.tableSnapshot = snapshot;
    
    undoLog_.push_back(entry);
}

void TransactionManager::clear() {
    std::lock_guard<std::mutex> lock(mutex_);
    undoLog_.clear();
    savepoints_.clear();
    inTransaction_ = false;
}

Status TransactionManager::performRollback(const Vector<TransactionLogEntry>& logs,
                                             size_t fromIndex, size_t toIndex) {
    auto& storage = StorageEngine::instance();
    
    for (size_t i = fromIndex; i > toIndex && i > 0; --i) {
        const auto& entry = logs[i - 1];
        
        switch (entry.type) {
            case TransactionLogType::INSERT: {
                auto table = storage.getTable(entry.dbName, entry.tableName);
                break;
            }
            case TransactionLogType::CREATE_TABLE: {
                storage.dropTable(entry.dbName, entry.schema.name);
                break;
            }
            case TransactionLogType::DROP_TABLE: {
                if (entry.tableSnapshot) {
                    if (storage.createTable(entry.dbName, entry.tableSnapshot->schema()).ok()) {
                    }
                }
                break;
            }
            default:
                break;
        }
    }
    
    return Status::OK();
}

FlashDBClient::FlashDBClient() 
    : connected_(false), localExecutor_(nullptr), useLocal_(true) {}

FlashDBClient::~FlashDBClient() {
    disconnect();
}

Status FlashDBClient::connect(const ConnectionConfig& config) {
    config_ = config;
    currentDb_ = config.database;
    
    if (config.host == "localhost" || config.host == "127.0.0.1" || config.host.empty()) {
        useLocal_ = true;
        localExecutor_ = new QueryExecutor();
    } else {
        useLocal_ = false;
    }
    
    connected_ = true;
    return Status::OK();
}

Status FlashDBClient::connect(const String& host, u16 port) {
    ConnectionConfig config;
    config.host = host;
    config.port = port;
    return connect(config);
}

void FlashDBClient::disconnect() {
    if (localExecutor_) {
        delete localExecutor_;
        localExecutor_ = nullptr;
    }
    connected_ = false;
}

bool FlashDBClient::isConnected() const {
    return connected_;
}

QueryResult FlashDBClient::execute(const String& sql) {
    if (!connected_) {
        QueryResult result;
        result.success = false;
        result.errorMessage = "Not connected";
        return result;
    }
    
    if (useLocal_ && localExecutor_) {
        return localExecutor_->execute(sql);
    }
    
    QueryResult result;
    result.success = false;
    result.errorMessage = "Remote execution not implemented";
    return result;
}

QueryResult FlashDBClient::query(const String& sql) {
    return execute(sql);
}

Status FlashDBClient::insert(const String& table, const Row& row) {
    std::ostringstream oss;
    oss << "INSERT INTO " << table << " VALUES (";
    for (size_t i = 0; i < row.size(); ++i) {
        if (i > 0) oss << ", ";
        const auto& val = row[i];
        if (val.isNull()) {
            oss << "NULL";
        } else if (val.type() == DataType::STRING) {
            oss << "'" << escapeSQLString(val.toString()) << "'";
        } else {
            oss << val.toString();
        }
    }
    oss << ")";
    
    auto result = execute(oss.str());
    if (!result.success) {
        return Status::Error(result.errorMessage);
    }
    return Status::OK();
}

Status FlashDBClient::insertBatch(const String& table, const Vector<Row>& rows) {
    if (rows.empty()) return Status::OK();
    
    std::ostringstream oss;
    oss << "INSERT INTO " << table << " VALUES ";
    
    for (size_t r = 0; r < rows.size(); ++r) {
        if (r > 0) oss << ", ";
        oss << "(";
        const auto& row = rows[r];
        for (size_t i = 0; i < row.size(); ++i) {
            if (i > 0) oss << ", ";
            const auto& val = row[i];
            if (val.isNull()) {
                oss << "NULL";
            } else if (val.type() == DataType::STRING) {
                oss << "'" << escapeSQLString(val.toString()) << "'";
            } else {
                oss << val.toString();
            }
        }
        oss << ")";
    }
    
    auto result = execute(oss.str());
    if (!result.success) {
        return Status::Error(result.errorMessage);
    }
    return Status::OK();
}

Status FlashDBClient::useDatabase(const String& dbName) {
    auto result = execute("USE " + dbName);
    if (!result.success) {
        return Status::Error(result.errorMessage);
    }
    currentDb_ = dbName;
    return Status::OK();
}

Status FlashDBClient::createDatabase(const String& dbName) {
    auto result = execute("CREATE DATABASE " + dbName);
    if (!result.success) {
        return Status::Error(result.errorMessage);
    }
    return Status::OK();
}

Status FlashDBClient::dropDatabase(const String& dbName) {
    auto result = execute("DROP DATABASE " + dbName);
    if (!result.success) {
        return Status::Error(result.errorMessage);
    }
    return Status::OK();
}

Vector<String> FlashDBClient::listDatabases() {
    Vector<String> result;
    auto queryResult = execute("SHOW DATABASES");
    if (queryResult.success) {
        for (const auto& row : queryResult.rows) {
            if (!row.empty()) {
                auto s = row[0].get<String>();
                if (s) result.push_back(*s);
            }
        }
    }
    return result;
}

Status FlashDBClient::createTable(const TableSchema& schema) {
    std::ostringstream oss;
    oss << "CREATE TABLE " << schema.name << " (";
    
    for (size_t i = 0; i < schema.columns.size(); ++i) {
        if (i > 0) oss << ", ";
        const auto& col = schema.columns[i];
        oss << col.name << " ";
        
        switch (col.type) {
            case DataType::INT8: oss << "TINYINT"; break;
            case DataType::INT16: oss << "SMALLINT"; break;
            case DataType::INT32: oss << "INT"; break;
            case DataType::INT64: oss << "BIGINT"; break;
            case DataType::FLOAT32: oss << "FLOAT"; break;
            case DataType::FLOAT64: oss << "DOUBLE"; break;
            case DataType::BOOLEAN: oss << "BOOLEAN"; break;
            case DataType::STRING: oss << "VARCHAR(255)"; break;
            case DataType::DATE: oss << "DATE"; break;
            case DataType::DATETIME: oss << "DATETIME"; break;
            default: oss << "VARCHAR(255)";
        }
        
        if (!col.nullable) {
            oss << " NOT NULL";
        }
        if (col.isPrimaryKey) {
            oss << " PRIMARY KEY";
        }
    }
    
    oss << ")";
    
    auto result = execute(oss.str());
    if (!result.success) {
        return Status::Error(result.errorMessage);
    }
    return Status::OK();
}

Status FlashDBClient::dropTable(const String& table) {
    auto result = execute("DROP TABLE " + table);
    if (!result.success) {
        return Status::Error(result.errorMessage);
    }
    return Status::OK();
}

Vector<String> FlashDBClient::listTables() {
    Vector<String> result;
    auto queryResult = execute("SHOW TABLES");
    if (queryResult.success) {
        for (const auto& row : queryResult.rows) {
            if (!row.empty()) {
                auto s = row[0].get<String>();
                if (s) result.push_back(*s);
            }
        }
    }
    return result;
}

Optional<TableSchema> FlashDBClient::getTableSchema(const String& table) {
    auto queryResult = execute("SHOW COLUMNS FROM " + table);
    if (!queryResult.success) {
        return std::nullopt;
    }
    
    TableSchema schema;
    schema.name = table;
    
    for (const auto& row : queryResult.rows) {
        if (row.size() >= 3) {
            ColumnSchema col;
            auto name = row[0].get<String>();
            if (name) col.name = *name;
            
            auto type = row[1].get<String>();
            if (type) {
                String t = *type;
                std::transform(t.begin(), t.end(), t.begin(),
                              [](char c) { return static_cast<char>(std::toupper(c)); });
                
                if (t.find("TINYINT") != String::npos) col.type = DataType::INT8;
                else if (t.find("SMALLINT") != String::npos) col.type = DataType::INT16;
                else if (t.find("BIGINT") != String::npos) col.type = DataType::INT64;
                else if (t.find("INT") != String::npos) col.type = DataType::INT32;
                else if (t.find("FLOAT") != String::npos) col.type = DataType::FLOAT32;
                else if (t.find("DOUBLE") != String::npos) col.type = DataType::FLOAT64;
                else if (t.find("BOOLEAN") != String::npos || t.find("BOOL") != String::npos) 
                    col.type = DataType::BOOLEAN;
                else if (t.find("DATE") != String::npos) col.type = DataType::DATE;
                else if (t.find("DATETIME") != String::npos || t.find("TIMESTAMP") != String::npos) 
                    col.type = DataType::DATETIME;
                else col.type = DataType::STRING;
            }
            
            auto nullable = row[2].get<String>();
            if (nullable) {
                col.nullable = (*nullable == "YES");
            }
            
            schema.columns.push_back(col);
        }
    }
    
    return schema;
}

Status FlashDBClient::addIndex(const String& table, const String& indexName, const Vector<String>& columns) {
    std::ostringstream oss;
    oss << "CREATE INDEX " << indexName << " ON " << table << " (";
    for (size_t i = 0; i < columns.size(); ++i) {
        if (i > 0) oss << ", ";
        oss << columns[i];
    }
    oss << ")";
    
    auto result = execute(oss.str());
    if (!result.success) {
        return Status::Error(result.errorMessage);
    }
    return Status::OK();
}

Status FlashDBClient::dropIndex(const String& table, const String& indexName) {
    auto result = execute("DROP INDEX " + indexName + " ON " + table);
    if (!result.success) {
        return Status::Error(result.errorMessage);
    }
    return Status::OK();
}

Status FlashDBClient::ping() {
    auto result = execute("SELECT 1");
    return result.success ? Status::OK() : Status::Error("Ping failed");
}

LocalClient::LocalClient() 
    : storage_(&StorageEngine::instance()) {}

LocalClient::~LocalClient() {}

QueryResult LocalClient::execute(const String& sql) {
    return executor_.execute(sql);
}

Status LocalClient::useDatabase(const String& dbName) {
    if (storage_->selectDatabase(dbName)) {
        currentDb_ = dbName;
        executor_.setCurrentDatabase(dbName);
        return Status::OK();
    }
    return Status::NotFound("Database not found");
}

Status LocalClient::createDatabase(const String& dbName) {
    return storage_->createDatabase(dbName);
}

Status LocalClient::dropDatabase(const String& dbName) {
    return storage_->dropDatabase(dbName);
}

Vector<String> LocalClient::listDatabases() {
    return storage_->listDatabases();
}

Status LocalClient::createTable(const TableSchema& schema) {
    return storage_->createTable(schema);
}

Status LocalClient::dropTable(const String& table) {
    return storage_->dropTable(table);
}

Vector<String> LocalClient::listTables() {
    if (currentDb_.empty()) {
        return storage_->listTables();
    }
    return storage_->listTables(currentDb_);
}

SharedPtr<Table> LocalClient::getTable(const String& table) {
    if (currentDb_.empty()) {
        return storage_->getTable(table);
    }
    return storage_->getTable(currentDb_, table);
}

Status LocalClient::insert(const String& table, const Row& row) {
    if (currentDb_.empty()) {
        return storage_->insert(table, row);
    }
    return storage_->insert(currentDb_, table, row);
}

Status LocalClient::insertBatch(const String& table, const Vector<Row>& rows) {
    if (currentDb_.empty()) {
        return storage_->insertBatch(table, rows);
    }
    return storage_->insertBatch(currentDb_, table, rows);
}

QueryBuilder::QueryBuilder() : distinct_(false) {}

QueryBuilder& QueryBuilder::select(const Vector<String>& columns) {
    selects_ = columns;
    distinct_ = false;
    return *this;
}

QueryBuilder& QueryBuilder::selectDistinct(const Vector<String>& columns) {
    selects_ = columns;
    distinct_ = true;
    return *this;
}

QueryBuilder& QueryBuilder::from(const String& table) {
    fromTable_ = table;
    return *this;
}

QueryBuilder& QueryBuilder::where(const String& condition) {
    wheres_.push_back(condition);
    return *this;
}

QueryBuilder& QueryBuilder::andWhere(const String& condition) {
    andWheres_.push_back(condition);
    return *this;
}

QueryBuilder& QueryBuilder::orWhere(const String& condition) {
    orWheres_.push_back(condition);
    return *this;
}

QueryBuilder& QueryBuilder::groupBy(const Vector<String>& columns) {
    groupBys_ = columns;
    return *this;
}

QueryBuilder& QueryBuilder::having(const String& condition) {
    having_ = condition;
    return *this;
}

QueryBuilder& QueryBuilder::orderBy(const String& column, bool ascending) {
    orderBys_.emplace_back(column, ascending);
    return *this;
}

QueryBuilder& QueryBuilder::limit(i64 count) {
    limit_ = count;
    return *this;
}

QueryBuilder& QueryBuilder::offset(i64 count) {
    offset_ = count;
    return *this;
}

QueryBuilder& QueryBuilder::join(const String& table, const String& condition, const String& type) {
    joins_.emplace_back(table, condition, type);
    return *this;
}

String QueryBuilder::build() const {
    std::ostringstream oss;
    
    oss << "SELECT ";
    if (distinct_) {
        oss << "DISTINCT ";
    }
    
    if (selects_.empty()) {
        oss << "*";
    } else {
        for (size_t i = 0; i < selects_.size(); ++i) {
            if (i > 0) oss << ", ";
            oss << selects_[i];
        }
    }
    
    if (!fromTable_.empty()) {
        oss << " FROM " << fromTable_;
    }
    
    for (const auto& join : joins_) {
        String type = std::get<2>(join);
        if (!type.empty() && type != "INNER") {
            oss << " " << type << " ";
        }
        oss << " JOIN " << std::get<0>(join) << " ON " << std::get<1>(join);
    }
    
    if (!wheres_.empty() || !andWheres_.empty()) {
        oss << " WHERE ";
        bool first = true;
        
        for (const auto& w : wheres_) {
            if (!first) oss << " AND ";
            oss << w;
            first = false;
        }
        
        for (const auto& w : andWheres_) {
            if (!first) oss << " AND ";
            oss << w;
            first = false;
        }
    }
    
    if (!groupBys_.empty()) {
        oss << " GROUP BY ";
        for (size_t i = 0; i < groupBys_.size(); ++i) {
            if (i > 0) oss << ", ";
            oss << groupBys_[i];
        }
    }
    
    if (!having_.empty()) {
        oss << " HAVING " << having_;
    }
    
    if (!orderBys_.empty()) {
        oss << " ORDER BY ";
        for (size_t i = 0; i < orderBys_.size(); ++i) {
            if (i > 0) oss << ", ";
            oss << orderBys_[i].first << " " << (orderBys_[i].second ? "ASC" : "DESC");
        }
    }
    
    if (limit_) {
        oss << " LIMIT " << *limit_;
    }
    
    if (offset_) {
        oss << " OFFSET " << *offset_;
    }
    
    return oss.str();
}

QueryResult QueryBuilder::execute(FlashDBClient& client) {
    return client.execute(build());
}

QueryResult QueryBuilder::execute(LocalClient& client) {
    return client.execute(build());
}

Transaction::Transaction(FlashDBClient* client)
    : client_(client), active_(false) {}

Transaction::~Transaction() {
    if (active_) {
        rollback();
    }
}

Status Transaction::begin() {
    if (active_) {
        return Status::Error("Transaction already active");
    }
    
    Status status = TransactionManager::instance().beginTransaction();
    if (status.ok()) {
        active_ = true;
    }
    return status;
}

Status Transaction::commit() {
    if (!active_) {
        return Status::Error("No active transaction");
    }
    
    Status status = TransactionManager::instance().commit();
    if (status.ok()) {
        active_ = false;
    }
    return status;
}

Status Transaction::rollback() {
    if (!active_) {
        return Status::Error("No active transaction");
    }
    
    Status status = TransactionManager::instance().rollback();
    active_ = false;
    return status;
}

Status Transaction::savepoint(const String& name) {
    if (!active_) {
        return Status::Error("No active transaction");
    }
    
    return TransactionManager::instance().savepoint(name);
}

Status Transaction::rollbackTo(const String& name) {
    if (!active_) {
        return Status::Error("No active transaction");
    }
    
    return TransactionManager::instance().rollbackTo(name);
}

Status Transaction::releaseSavepoint(const String& name) {
    if (!active_) {
        return Status::Error("No active transaction");
    }
    
    return Status::OK();
}

Status Transaction::beginGlobal() {
    return TransactionManager::instance().beginTransaction();
}

Status Transaction::commitGlobal() {
    return TransactionManager::instance().commit();
}

Status Transaction::rollbackGlobal() {
    return TransactionManager::instance().rollback();
}

bool Transaction::isInGlobalTransaction() {
    return TransactionManager::instance().isInTransaction();
}

}
