#include "flashdb/persistence/WAL.h"
#include <cstring>

namespace flashdb {

WALWriter::WALWriter() : lastSeqNum_(0) {}

WALWriter::~WALWriter() {
    close();
}

Status WALWriter::open(const String& path) {
    std::lock_guard<std::mutex> lock(mutex_);
    
    path_ = path;
    file_.open(path, std::ios::binary | std::ios::app);
    if (!file_.is_open()) {
        return Status::IO_ERROR;
    }
    
    file_.seekp(0, std::ios::end);
    lastSeqNum_ = 0;
    
    return Status::OK();
}

void WALWriter::close() {
    std::lock_guard<std::mutex> lock(mutex_);
    if (file_.is_open()) {
        file_.flush();
        file_.close();
    }
}

bool WALWriter::isOpen() const {
    return file_.is_open();
}

u32 WALWriter::computeChecksum(const u8* data, size_t size) {
    u32 checksum = 0;
    for (size_t i = 0; i < size; ++i) {
        checksum = (checksum << 5) - checksum + data[i];
    }
    return checksum;
}

Status WALWriter::writeEntry(WALEntryType type, const Vector<u8>& payload) {
    std::lock_guard<std::mutex> lock(mutex_);
    
    if (!file_.is_open()) {
        return Status::IO_ERROR;
    }
    
    WALEntryHeader header;
    header.magic = 0x464C4153;
    header.type = type;
    header.payloadSize = static_cast<u32>(payload.size());
    header.sequenceNumber = ++lastSeqNum_;
    header.timestamp = std::chrono::duration_cast<std::chrono::milliseconds>(
        std::chrono::system_clock::now().time_since_epoch()).count();
    header.checksum = computeChecksum(payload.data(), payload.size());
    
    file_.write(reinterpret_cast<const char*>(&header), sizeof(header));
    if (!payload.empty()) {
        file_.write(reinterpret_cast<const char*>(payload.data()), payload.size());
    }
    
    return Status::OK();
}

Status WALWriter::writeString(const String& s) {
    u32 len = static_cast<u32>(s.size());
    file_.write(reinterpret_cast<const char*>(&len), sizeof(len));
    if (len > 0) {
        file_.write(s.data(), len);
    }
    return Status::OK();
}

Status WALWriter::writeValue(const Value& val) {
    u8 type = static_cast<u8>(val.type());
    file_.write(reinterpret_cast<const char*>(&type), sizeof(type));
    
    switch (val.type()) {
        case DataType::NULL_TYPE:
            break;
        case DataType::INT8: {
            i8 v = val.get<i8>().value_or(0);
            file_.write(reinterpret_cast<const char*>(&v), sizeof(v));
            break;
        }
        case DataType::INT16: {
            i16 v = val.get<i16>().value_or(0);
            file_.write(reinterpret_cast<const char*>(&v), sizeof(v));
            break;
        }
        case DataType::INT32: {
            i32 v = val.get<i32>().value_or(0);
            file_.write(reinterpret_cast<const char*>(&v), sizeof(v));
            break;
        }
        case DataType::INT64: {
            i64 v = val.get<i64>().value_or(0);
            file_.write(reinterpret_cast<const char*>(&v), sizeof(v));
            break;
        }
        case DataType::UINT8: {
            u8 v = val.get<u8>().value_or(0);
            file_.write(reinterpret_cast<const char*>(&v), sizeof(v));
            break;
        }
        case DataType::UINT16: {
            u16 v = val.get<u16>().value_or(0);
            file_.write(reinterpret_cast<const char*>(&v), sizeof(v));
            break;
        }
        case DataType::UINT32: {
            u32 v = val.get<u32>().value_or(0);
            file_.write(reinterpret_cast<const char*>(&v), sizeof(v));
            break;
        }
        case DataType::UINT64: {
            u64 v = val.get<u64>().value_or(0);
            file_.write(reinterpret_cast<const char*>(&v), sizeof(v));
            break;
        }
        case DataType::FLOAT32: {
            f32 v = val.get<f32>().value_or(0.0f);
            file_.write(reinterpret_cast<const char*>(&v), sizeof(v));
            break;
        }
        case DataType::FLOAT64: {
            f64 v = val.get<f64>().value_or(0.0);
            file_.write(reinterpret_cast<const char*>(&v), sizeof(v));
            break;
        }
        case DataType::BOOLEAN: {
            bool v = val.get<bool>().value_or(false);
            file_.write(reinterpret_cast<const char*>(&v), sizeof(v));
            break;
        }
        case DataType::STRING: {
            auto s = val.get<String>();
            writeString(s.value_or(""));
            break;
        }
        case DataType::DATE: {
            auto d = val.get<Date>();
            if (d) {
                file_.write(reinterpret_cast<const char*>(&d->year), sizeof(d->year));
                file_.write(reinterpret_cast<const char*>(&d->month), sizeof(d->month));
                file_.write(reinterpret_cast<const char*>(&d->day), sizeof(d->day));
            }
            break;
        }
        case DataType::DATETIME: {
            auto dt = val.get<DateTime>();
            if (dt) {
                file_.write(reinterpret_cast<const char*>(&dt->year), sizeof(dt->year));
                file_.write(reinterpret_cast<const char*>(&dt->month), sizeof(dt->month));
                file_.write(reinterpret_cast<const char*>(&dt->day), sizeof(dt->day));
                file_.write(reinterpret_cast<const char*>(&dt->hour), sizeof(dt->hour));
                file_.write(reinterpret_cast<const char*>(&dt->minute), sizeof(dt->minute));
                file_.write(reinterpret_cast<const char*>(&dt->second), sizeof(dt->second));
                file_.write(reinterpret_cast<const char*>(&dt->microsecond), sizeof(dt->microsecond));
            }
            break;
        }
        default:
            break;
    }
    
    return Status::OK();
}

Status WALWriter::writeInsert(const String& dbName, const String& tableName, const Row& row) {
    Vector<u8> payload;
    std::ostringstream oss;
    
    u32 dbLen = static_cast<u32>(dbName.size());
    u32 tableLen = static_cast<u32>(tableName.size());
    u32 rowSize = static_cast<u32>(row.size());
    
    payload.insert(payload.end(), reinterpret_cast<u8*>(&dbLen), reinterpret_cast<u8*>(&dbLen) + sizeof(dbLen));
    payload.insert(payload.end(), dbName.begin(), dbName.end());
    payload.insert(payload.end(), reinterpret_cast<u8*>(&tableLen), reinterpret_cast<u8*>(&tableLen) + sizeof(tableLen));
    payload.insert(payload.end(), tableName.begin(), tableName.end());
    payload.insert(payload.end(), reinterpret_cast<u8*>(&rowSize), reinterpret_cast<u8*>(&rowSize) + sizeof(rowSize));
    
    return writeEntry(WALEntryType::INSERT, payload);
}

Status WALWriter::writeInsertBatch(const String&, const String&, const Vector<Row>&) {
    return Status::OK();
}

Status WALWriter::writeCreateTable(const String&, const TableSchema&) {
    return Status::OK();
}

Status WALWriter::writeDropTable(const String&, const String&) {
    return Status::OK();
}

Status WALWriter::writeCheckpoint() {
    return writeEntry(WALEntryType::CHECKPOINT, {});
}

Status WALWriter::writeBeginTransaction() {
    return writeEntry(WALEntryType::BEGIN_TRANSACTION, {});
}

Status WALWriter::writeCommit() {
    return writeEntry(WALEntryType::COMMIT, {});
}

Status WALWriter::writeRollback() {
    return writeEntry(WALEntryType::ROLLBACK, {});
}

Status WALWriter::flush() {
    std::lock_guard<std::mutex> lock(mutex_);
    if (file_.is_open()) {
        file_.flush();
    }
    return Status::OK();
}

Status WALWriter::sync() {
    return Status::OK();
}

WALReader::WALReader() {}

WALReader::~WALReader() {
    close();
}

Status WALReader::open(const String& path) {
    path_ = path;
    file_.open(path, std::ios::binary);
    return file_.is_open() ? Status::OK() : Status::IO_ERROR;
}

void WALReader::close() {
    if (file_.is_open()) {
        file_.close();
    }
}

bool WALReader::isOpen() const {
    return file_.is_open();
}

Optional<WALEntryHeader> WALReader::readHeader() {
    if (!file_.is_open()) return std::nullopt;
    
    WALEntryHeader header;
    file_.read(reinterpret_cast<char*>(&header), sizeof(header));
    if (file_.gcount() != sizeof(header)) {
        return std::nullopt;
    }
    
    if (header.magic != 0x464C4153) {
        return std::nullopt;
    }
    
    return header;
}

Optional<Vector<u8>> WALReader::readPayload(const WALEntryHeader& header) {
    if (!file_.is_open() || header.payloadSize == 0) {
        return Vector<u8>();
    }
    
    Vector<u8> payload(header.payloadSize);
    file_.read(reinterpret_cast<char*>(payload.data()), header.payloadSize);
    if (static_cast<size_t>(file_.gcount()) != header.payloadSize) {
        return std::nullopt;
    }
    
    return payload;
}

bool WALReader::hasMore() const {
    return file_.is_open() && !file_.eof();
}

void WALReader::reset() {
    if (file_.is_open()) {
        file_.clear();
        file_.seekg(0);
    }
}

u64 WALReader::currentPosition() const {
    if (!file_.is_open()) return 0;
    return static_cast<u64>(file_.tellg());
}

WALReplayer::WALReplayer(StorageEngine* storage) 
    : storage_(storage), entriesReplayed_(0) {}

Status WALReplayer::replay(const String& walPath) {
    WALReader reader;
    Status status = reader.open(walPath);
    if (!status.ok()) return status;
    
    entriesReplayed_ = 0;
    
    while (reader.hasMore()) {
        auto header = reader.readHeader();
        if (!header) break;
        
        auto payload = reader.readPayload(*header);
        if (!payload) {
            lastError_ = "Failed to read payload for entry " + 
                std::to_string(header->sequenceNumber);
            break;
        }
        
        status = replayEntry(header->type, *payload);
        if (!status.ok()) {
            lastError_ = status.message();
            break;
        }
        
        entriesReplayed_++;
    }
    
    reader.close();
    return Status::OK();
}

Status WALReplayer::replayEntry(WALEntryType, const Vector<u8>&) {
    return Status::OK();
}

}
