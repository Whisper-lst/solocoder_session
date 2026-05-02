#ifndef FLASHDB_WAL_H
#define FLASHDB_WAL_H

#include "flashdb/core/Common.h"
#include "flashdb/core/Table.h"
#include <fstream>
#include <mutex>

namespace flashdb {

enum class WALEntryType : u8 {
    INSERT,
    UPDATE,
    DELETE,
    CREATE_TABLE,
    DROP_TABLE,
    CREATE_INDEX,
    DROP_INDEX,
    CHECKPOINT,
    BEGIN_TRANSACTION,
    COMMIT,
    ROLLBACK
};

struct WALEntryHeader {
    u32 magic;
    WALEntryType type;
    u32 payloadSize;
    u64 sequenceNumber;
    u64 timestamp;
    u32 checksum;
};

class WALWriter {
public:
    WALWriter();
    ~WALWriter();
    
    Status open(const String& path);
    void close();
    bool isOpen() const;
    
    Status writeInsert(const String& dbName, const String& tableName, const Row& row);
    Status writeInsertBatch(const String& dbName, const String& tableName, const Vector<Row>& rows);
    Status writeCreateTable(const String& dbName, const TableSchema& schema);
    Status writeDropTable(const String& dbName, const String& tableName);
    Status writeCheckpoint();
    Status writeBeginTransaction();
    Status writeCommit();
    Status writeRollback();
    
    u64 lastSequenceNumber() const { return lastSeqNum_; }
    const String& path() const { return path_; }
    
    Status flush();
    Status sync();

private:
    std::ofstream file_;
    String path_;
    u64 lastSeqNum_;
    mutable std::mutex mutex_;
    
    u32 computeChecksum(const u8* data, size_t size);
    Status writeEntry(WALEntryType type, const Vector<u8>& payload);
    Status writeString(const String& s);
    Status writeValue(const Value& val);
};

class WALReader {
public:
    WALReader();
    ~WALReader();
    
    Status open(const String& path);
    void close();
    bool isOpen() const;
    
    Optional<WALEntryHeader> readHeader();
    Optional<Vector<u8>> readPayload(const WALEntryHeader& header);
    bool hasMore() const;
    
    void reset();
    u64 currentPosition() const;

private:
    std::ifstream file_;
    String path_;
};

class WALReplayer {
public:
    WALReplayer(StorageEngine* storage);
    
    Status replay(const String& walPath);
    Status replayEntry(WALEntryType type, const Vector<u8>& payload);
    
    size_t entriesReplayed() const { return entriesReplayed_; }
    const String& lastError() const { return lastError_; }

private:
    StorageEngine* storage_;
    size_t entriesReplayed_;
    String lastError_;
    
    Status replayInsert(const Vector<u8>& payload);
    Status replayInsertBatch(const Vector<u8>& payload);
    Status replayCreateTable(const Vector<u8>& payload);
    Status replayDropTable(const Vector<u8>& payload);
    
    String readString(const u8*& ptr, size_t& remaining);
    Value readValue(const u8*& ptr, size_t& remaining);
};

}

#endif
