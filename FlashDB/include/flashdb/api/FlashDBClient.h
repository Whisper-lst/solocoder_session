#ifndef FLASHDB_CLIENT_H
#define FLASHDB_CLIENT_H

#include "flashdb/core/Common.h"
#include "flashdb/core/Table.h"
#include "flashdb/sql/QueryExecutor.h"
#include <stack>
#include <mutex>

namespace flashdb {

enum class TransactionLogType : u8 {
    INSERT,
    DELETE,
    CREATE_TABLE,
    DROP_TABLE,
    SAVEPOINT
};

struct TransactionLogEntry {
    TransactionLogType type;
    String dbName;
    String tableName;
    Row row;
    size_t rowIndex;
    TableSchema schema;
    String savepointName;
    SharedPtr<Table> tableSnapshot;
};

struct Savepoint {
    String name;
    size_t logIndex;
};

class TransactionManager {
public:
    static TransactionManager& instance();
    
    Status beginTransaction();
    Status commit();
    Status rollback();
    
    Status savepoint(const String& name);
    Status rollbackTo(const String& name);
    
    bool isInTransaction() const;
    
    void logInsert(const String& dbName, const String& tableName, 
                    const Row& row, size_t rowIndex);
    void logCreateTable(const String& dbName, const TableSchema& schema);
    void logDropTable(const String& dbName, const String& tableName,
                      SharedPtr<Table> snapshot);
    
    void clear();
    
private:
    TransactionManager() : inTransaction_(false) {}
    
    Status performRollback(const Vector<TransactionLogEntry>& logs, 
                            size_t fromIndex, size_t toIndex);
    
    Vector<TransactionLogEntry> undoLog_;
    std::unordered_map<String, size_t> savepoints_;
    bool inTransaction_;
    mutable std::mutex mutex_;
};

struct ConnectionConfig {
    String host;
    u16 port;
    String username;
    String password;
    String database;
    u32 timeoutMs;
    bool useSSL;
    
    ConnectionConfig()
        : host("127.0.0.1"), port(8080), timeoutMs(30000), useSSL(false) {}
};

class FlashDBClient {
public:
    FlashDBClient();
    ~FlashDBClient();
    
    Status connect(const ConnectionConfig& config);
    Status connect(const String& host, u16 port = 8080);
    void disconnect();
    bool isConnected() const;
    
    QueryResult execute(const String& sql);
    QueryResult query(const String& sql);
    
    Status insert(const String& table, const Row& row);
    Status insertBatch(const String& table, const Vector<Row>& rows);
    
    Status useDatabase(const String& dbName);
    Status createDatabase(const String& dbName);
    Status dropDatabase(const String& dbName);
    Vector<String> listDatabases();
    
    Status createTable(const TableSchema& schema);
    Status dropTable(const String& table);
    Vector<String> listTables();
    Optional<TableSchema> getTableSchema(const String& table);
    
    Status addIndex(const String& table, const String& indexName, const Vector<String>& columns);
    Status dropIndex(const String& table, const String& indexName);
    
    Status ping();
    
    const String& currentDatabase() const { return currentDb_; }
    const ConnectionConfig& config() const { return config_; }

private:
    ConnectionConfig config_;
    String currentDb_;
    bool connected_;
    
    QueryExecutor* localExecutor_;
    bool useLocal_;
};

class LocalClient {
public:
    LocalClient();
    ~LocalClient();
    
    QueryResult execute(const String& sql);
    Status useDatabase(const String& dbName);
    Status createDatabase(const String& dbName);
    Status dropDatabase(const String& dbName);
    Vector<String> listDatabases();
    
    Status createTable(const TableSchema& schema);
    Status dropTable(const String& table);
    Vector<String> listTables();
    
    SharedPtr<Table> getTable(const String& table);
    
    Status insert(const String& table, const Row& row);
    Status insertBatch(const String& table, const Vector<Row>& rows);

private:
    StorageEngine* storage_;
    QueryExecutor executor_;
    String currentDb_;
};

class Transaction {
public:
    Transaction(FlashDBClient* client = nullptr);
    ~Transaction();
    
    Status begin();
    Status commit();
    Status rollback();
    
    Status savepoint(const String& name);
    Status rollbackTo(const String& name);
    Status releaseSavepoint(const String& name);
    
    bool isActive() const { return active_; }
    
    static Status beginGlobal();
    static Status commitGlobal();
    static Status rollbackGlobal();
    static bool isInGlobalTransaction();

private:
    FlashDBClient* client_;
    bool active_;
};

class QueryBuilder {
public:
    QueryBuilder();
    
    QueryBuilder& select(const Vector<String>& columns);
    QueryBuilder& selectDistinct(const Vector<String>& columns);
    QueryBuilder& from(const String& table);
    QueryBuilder& where(const String& condition);
    QueryBuilder& andWhere(const String& condition);
    QueryBuilder& orWhere(const String& condition);
    QueryBuilder& groupBy(const Vector<String>& columns);
    QueryBuilder& having(const String& condition);
    QueryBuilder& orderBy(const String& column, bool ascending = true);
    QueryBuilder& limit(i64 count);
    QueryBuilder& offset(i64 count);
    QueryBuilder& join(const String& table, const String& condition, const String& type = "INNER");
    
    String build() const;
    QueryResult execute(FlashDBClient& client);
    QueryResult execute(LocalClient& client);

private:
    Vector<String> selects_;
    bool distinct_;
    String fromTable_;
    Vector<String> wheres_;
    Vector<String> andWheres_;
    Vector<String> orWheres_;
    Vector<String> groupBys_;
    String having_;
    Vector<std::pair<String, bool>> orderBys_;
    Optional<i64> limit_;
    Optional<i64> offset_;
    Vector<std::tuple<String, String, String>> joins_;
};

}

#endif
