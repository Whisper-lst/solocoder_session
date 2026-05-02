#ifndef FLASHDB_SNAPSHOT_H
#define FLASHDB_SNAPSHOT_H

#include "flashdb/core/Common.h"
#include "flashdb/core/Table.h"
#include "flashdb/core/StorageEngine.h"
#include <fstream>

namespace flashdb {

struct SnapshotHeader {
    u32 magic;
    u32 version;
    u64 timestamp;
    u32 databaseCount;
    u64 totalRows;
    u32 checksum;
};

struct DatabaseSnapshotHeader {
    u32 nameLength;
    u32 tableCount;
};

struct TableSnapshotHeader {
    u32 nameLength;
    u32 columnCount;
    u64 rowCount;
    u32 indexCount;
};

struct ColumnSnapshotHeader {
    u32 nameLength;
    DataType type;
    bool nullable;
    u64 valueCount;
    u64 nullCount;
};

class SnapshotWriter {
public:
    SnapshotWriter();
    ~SnapshotWriter();
    
    Status open(const String& path);
    void close();
    bool isOpen() const;
    
    Status writeStorageEngine(const StorageEngine& engine);
    Status writeDatabase(const String& dbName, const Vector<SharedPtr<Table>>& tables);
    Status writeTable(const Table& table);
    Status writeColumn(const IColumn& column, const ColumnSchema& schema);
    
    Status flush();

private:
    std::ofstream file_;
    String path_;
    
    Status writeString(const String& s);
    Status writeValue(const Value& val);
    Status writeHeader(const SnapshotHeader& header);
    u32 computeChecksum(const u8* data, size_t size);
};

class SnapshotReader {
public:
    SnapshotReader();
    ~SnapshotReader();
    
    Status open(const String& path);
    void close();
    bool isOpen() const;
    
    Status readStorageEngine(StorageEngine& engine);
    Status readDatabase(String& outDbName, Vector<TableSchema>& outSchemas);
    Status readTable(TableSchema& outSchema, Vector<Row>& outRows);
    
    Optional<SnapshotHeader> readHeader();

private:
    std::ifstream file_;
    String path_;
    
    Optional<String> readString();
    Optional<Value> readValue(DataType type);
    Status readColumn(IColumn& column, size_t rowCount);
};

class SnapshotManager {
public:
    SnapshotManager(const String& baseDir, StorageEngine* storage);
    
    Status createSnapshot(const String& name = "");
    Status restoreSnapshot(const String& name);
    Status deleteSnapshot(const String& name);
    
    Vector<String> listSnapshots() const;
    
    void setAutoSnapshotEnabled(bool enabled) { autoSnapshotEnabled_ = enabled; }
    void setAutoSnapshotInterval(u64 seconds) { autoSnapshotIntervalSec_ = seconds; }
    
    Status checkAutoSnapshot();

private:
    String baseDir_;
    StorageEngine* storage_;
    bool autoSnapshotEnabled_;
    u64 autoSnapshotIntervalSec_;
    u64 lastSnapshotTime_;
    
    String generateSnapshotName() const;
    String getSnapshotPath(const String& name) const;
};

}

#endif
