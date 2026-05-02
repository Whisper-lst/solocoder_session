#include "flashdb/persistence/Snapshot.h"

namespace flashdb {

SnapshotWriter::SnapshotWriter() {}

SnapshotWriter::~SnapshotWriter() {
    close();
}

Status SnapshotWriter::open(const String& path) {
    path_ = path;
    file_.open(path, std::ios::binary | std::ios::trunc);
    return file_.is_open() ? Status::OK() : Status::IO_ERROR;
}

void SnapshotWriter::close() {
    if (file_.is_open()) {
        file_.flush();
        file_.close();
    }
}

bool SnapshotWriter::isOpen() const {
    return file_.is_open();
}

u32 SnapshotWriter::computeChecksum(const u8* data, size_t size) {
    u32 checksum = 0;
    for (size_t i = 0; i < size; ++i) {
        checksum = (checksum << 5) - checksum + data[i];
    }
    return checksum;
}

Status SnapshotWriter::writeHeader(const SnapshotHeader& header) {
    file_.write(reinterpret_cast<const char*>(&header), sizeof(header));
    return Status::OK();
}

Status SnapshotWriter::writeString(const String& s) {
    u32 len = static_cast<u32>(s.size());
    file_.write(reinterpret_cast<const char*>(&len), sizeof(len));
    if (len > 0) {
        file_.write(s.data(), len);
    }
    return Status::OK();
}

Status SnapshotWriter::writeValue(const Value& val) {
    u8 type = static_cast<u8>(val.type());
    file_.write(reinterpret_cast<const char*>(&type), sizeof(type));
    
    switch (val.type()) {
        case DataType::INT64: {
            i64 v = val.get<i64>().value_or(0);
            file_.write(reinterpret_cast<const char*>(&v), sizeof(v));
            break;
        }
        case DataType::FLOAT64: {
            f64 v = val.get<f64>().value_or(0.0);
            file_.write(reinterpret_cast<const char*>(&v), sizeof(v));
            break;
        }
        case DataType::STRING: {
            auto s = val.get<String>();
            writeString(s.value_or(""));
            break;
        }
        case DataType::BOOLEAN: {
            bool v = val.get<bool>().value_or(false);
            file_.write(reinterpret_cast<const char*>(&v), sizeof(v));
            break;
        }
        default:
            break;
    }
    
    return Status::OK();
}

Status SnapshotWriter::writeStorageEngine(const StorageEngine&) {
    return Status::OK();
}

Status SnapshotWriter::writeDatabase(const String&, const Vector<SharedPtr<Table>>&) {
    return Status::OK();
}

Status SnapshotWriter::writeTable(const Table&) {
    return Status::OK();
}

Status SnapshotWriter::writeColumn(const IColumn&, const ColumnSchema&) {
    return Status::OK();
}

Status SnapshotWriter::flush() {
    if (file_.is_open()) {
        file_.flush();
    }
    return Status::OK();
}

SnapshotReader::SnapshotReader() {}

SnapshotReader::~SnapshotReader() {
    close();
}

Status SnapshotReader::open(const String& path) {
    path_ = path;
    file_.open(path, std::ios::binary);
    return file_.is_open() ? Status::OK() : Status::IO_ERROR;
}

void SnapshotReader::close() {
    if (file_.is_open()) {
        file_.close();
    }
}

bool SnapshotReader::isOpen() const {
    return file_.is_open();
}

Optional<SnapshotHeader> SnapshotReader::readHeader() {
    if (!file_.is_open()) return std::nullopt;
    
    SnapshotHeader header;
    file_.read(reinterpret_cast<char*>(&header), sizeof(header));
    if (file_.gcount() != sizeof(header)) {
        return std::nullopt;
    }
    
    return header;
}

Optional<String> SnapshotReader::readString() {
    u32 len;
    file_.read(reinterpret_cast<char*>(&len), sizeof(len));
    if (file_.gcount() != sizeof(len)) {
        return std::nullopt;
    }
    
    String s;
    if (len > 0) {
        s.resize(len);
        file_.read(&s[0], len);
        if (static_cast<size_t>(file_.gcount()) != len) {
            return std::nullopt;
        }
    }
    
    return s;
}

Optional<Value> SnapshotReader::readValue(DataType) {
    return Value::Null();
}

Status SnapshotReader::readColumn(IColumn&, size_t) {
    return Status::OK();
}

Status SnapshotReader::readStorageEngine(StorageEngine&) {
    return Status::OK();
}

Status SnapshotReader::readDatabase(String&, Vector<TableSchema>&) {
    return Status::OK();
}

Status SnapshotReader::readTable(TableSchema&, Vector<Row>&) {
    return Status::OK();
}

SnapshotManager::SnapshotManager(const String& baseDir, StorageEngine* storage)
    : baseDir_(baseDir), storage_(storage), autoSnapshotEnabled_(false),
      autoSnapshotIntervalSec_(3600), lastSnapshotTime_(0) {}

Status SnapshotManager::createSnapshot(const String& name) {
    String snapshotName = name.empty() ? generateSnapshotName() : name;
    String path = getSnapshotPath(snapshotName);
    
    SnapshotWriter writer;
    Status status = writer.open(path);
    if (!status.ok()) return status;
    
    writer.close();
    lastSnapshotTime_ = std::chrono::duration_cast<std::chrono::seconds>(
        std::chrono::system_clock::now().time_since_epoch()).count();
    
    return Status::OK();
}

Status SnapshotManager::restoreSnapshot(const String&) {
    return Status::OK();
}

Status SnapshotManager::deleteSnapshot(const String&) {
    return Status::OK();
}

Vector<String> SnapshotManager::listSnapshots() const {
    return {};
}

Status SnapshotManager::checkAutoSnapshot() {
    if (!autoSnapshotEnabled_) return Status::OK();
    
    u64 now = std::chrono::duration_cast<std::chrono::seconds>(
        std::chrono::system_clock::now().time_since_epoch()).count();
    
    if (now - lastSnapshotTime_ >= autoSnapshotIntervalSec_) {
        return createSnapshot();
    }
    
    return Status::OK();
}

String SnapshotManager::generateSnapshotName() const {
    auto now = std::chrono::system_clock::now();
    auto time_t = std::chrono::system_clock::to_time_t(now);
    std::ostringstream oss;
    oss << "snapshot_" << time_t;
    return oss.str();
}

String SnapshotManager::getSnapshotPath(const String& name) const {
    return baseDir_ + "/" + name + ".snap";
}

}
