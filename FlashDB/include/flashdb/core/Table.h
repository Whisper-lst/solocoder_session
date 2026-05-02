#ifndef FLASHDB_TABLE_H
#define FLASHDB_TABLE_H

#include "flashdb/core/Common.h"
#include "flashdb/core/Column.h"
#include <unordered_map>
#include <shared_mutex>

namespace flashdb {

class IIndex {
public:
    virtual ~IIndex() = default;
    virtual const String& name() const = 0;
    virtual const Vector<String>& columnNames() const = 0;
    virtual void build(SharedPtr<IColumn> column) = 0;
    virtual Optional<Vector<size_t>> lookup(const Value& value) const = 0;
    virtual Optional<Vector<size_t>> rangeLookup(const Value& min, const Value& max) const = 0;
    virtual void insert(const Value& value, size_t rowIdx) = 0;
    virtual void remove(const Value& value, size_t rowIdx) = 0;
    virtual void clear() = 0;
};

class HashIndex : public IIndex {
public:
    HashIndex(const String& name, const Vector<String>& cols)
        : name_(name), columns_(cols) {}
    
    const String& name() const override { return name_; }
    const Vector<String>& columnNames() const override { return columns_; }
    
    void build(SharedPtr<IColumn> column) override {
        map_.clear();
        for (size_t i = 0; i < column->size(); ++i) {
            if (!column->isNullAt(i)) {
                auto val = column->getValue(i);
                map_[val.toString()].push_back(i);
            }
        }
    }
    
    Optional<Vector<size_t>> lookup(const Value& value) const override {
        auto it = map_.find(value.toString());
        if (it != map_.end()) {
            return it->second;
        }
        return std::nullopt;
    }
    
    Optional<Vector<size_t>> rangeLookup(const Value&, const Value&) const override {
        return std::nullopt;
    }
    
    void insert(const Value& value, size_t rowIdx) override {
        map_[value.toString()].push_back(rowIdx);
    }
    
    void remove(const Value& value, size_t rowIdx) override {
        auto it = map_.find(value.toString());
        if (it != map_.end()) {
            auto& vec = it->second;
            vec.erase(std::remove(vec.begin(), vec.end(), rowIdx), vec.end());
            if (vec.empty()) {
                map_.erase(it);
            }
        }
    }
    
    void clear() override { map_.clear(); }

private:
    String name_;
    Vector<String> columns_;
    std::unordered_map<String, Vector<size_t>> map_;
};

class Table {
public:
    Table() = default;
    explicit Table(const TableSchema& schema) : schema_(schema) {
        for (const auto& col : schema_.columns) {
            columns_.push_back(ColumnFactory::createColumn(col));
            columnMap_[col.name] = columns_.size() - 1;
        }
    }
    
    const TableSchema& schema() const { return schema_; }
    const String& name() const { return schema_.name; }
    size_t rowCount() const { 
        std::shared_lock lock(mutex_);
        return columns_.empty() ? 0 : columns_[0]->size(); 
    }
    size_t columnCount() const { return columns_.size(); }
    
    Status validateRow(const Row& row) const {
        if (row.size() != columns_.size()) {
            return Status::InvalidArgument(
                "Row size mismatch: expected " + std::to_string(columns_.size()) + 
                ", got " + std::to_string(row.size()));
        }
        
        for (size_t i = 0; i < row.size(); ++i) {
            const auto& colSchema = schema_.columns[i];
            const auto& val = row[i];
            
            if (val.isNull()) {
                if (!colSchema.nullable) {
                    return Status::InvalidArgument(
                        "Column '" + colSchema.name + "' cannot be null");
                }
                continue;
            }
            
            if (val.type() != colSchema.type) {
                return Status::TypeError(
                    "Column '" + colSchema.name + "' type mismatch");
            }
        }
        
        return Status::OK();
    }
    
    Status insertRow(const Row& row) {
        auto status = validateRow(row);
        if (!status.ok()) return status;
        
        std::unique_lock lock(mutex_);
        
        for (size_t i = 0; i < columns_.size(); ++i) {
            columns_[i]->appendValue(row[i]);
        }
        
        updateIndices(row, rowCount() - 1);
        
        return Status::OK();
    }
    
    Status insertRows(const Vector<Row>& rows) {
        if (rows.empty()) return Status::OK();
        
        for (const auto& row : rows) {
            auto status = validateRow(row);
            if (!status.ok()) return status;
        }
        
        std::unique_lock lock(mutex_);
        size_t startIdx = rowCount();
        
        for (size_t r = 0; r < rows.size(); ++r) {
            const auto& row = rows[r];
            for (size_t i = 0; i < columns_.size(); ++i) {
                columns_[i]->appendValue(row[i]);
            }
            updateIndices(row, startIdx + r);
        }
        
        return Status::OK();
    }
    
    Optional<Row> getRow(size_t idx) const {
        std::shared_lock lock(mutex_);
        
        if (idx >= rowCount()) {
            return std::nullopt;
        }
        
        Row row;
        row.reserve(columns_.size());
        for (const auto& col : columns_) {
            row.push_back(col->getValue(idx));
        }
        return row;
    }
    
    SharedPtr<IColumn> getColumn(const String& colName) const {
        std::shared_lock lock(mutex_);
        
        auto it = columnMap_.find(colName);
        if (it == columnMap_.end()) {
            return nullptr;
        }
        return columns_[it->second];
    }
    
    SharedPtr<IColumn> getColumn(size_t idx) const {
        std::shared_lock lock(mutex_);
        
        if (idx >= columns_.size()) return nullptr;
        return columns_[idx];
    }
    
    i32 getColumnIndex(const String& colName) const {
        auto it = columnMap_.find(colName);
        if (it == columnMap_.end()) return -1;
        return static_cast<i32>(it->second);
    }
    
    Status addIndex(const String& indexName, const Vector<String>& colNames) {
        std::unique_lock lock(mutex_);
        
        if (indices_.count(indexName)) {
            return Status::AlreadyExists("Index '" + indexName + "' already exists");
        }
        
        for (const auto& colName : colNames) {
            if (!columnMap_.count(colName)) {
                return Status::NotFound("Column '" + colName + "' not found");
            }
        }
        
        auto index = std::make_shared<HashIndex>(indexName, colNames);
        if (!colNames.empty()) {
            auto colIdx = columnMap_[colNames[0]];
            index->build(columns_[colIdx]);
        }
        
        indices_[indexName] = index;
        for (const auto& colName : colNames) {
            columnIndices_[colName].push_back(index);
        }
        
        return Status::OK();
    }
    
    void removeIndex(const String& indexName) {
        std::unique_lock lock(mutex_);
        
        auto it = indices_.find(indexName);
        if (it == indices_.end()) return;
        
        for (const auto& colName : it->second->columnNames()) {
            auto& colIndices = columnIndices_[colName];
            colIndices.erase(
                std::remove(colIndices.begin(), colIndices.end(), it->second),
                colIndices.end()
            );
        }
        
        indices_.erase(it);
    }
    
    Optional<Vector<size_t>> indexLookup(const String& indexName, const Value& value) const {
        std::shared_lock lock(mutex_);
        
        auto it = indices_.find(indexName);
        if (it == indices_.end()) return std::nullopt;
        
        return it->second->lookup(value);
    }
    
    void truncate() {
        std::unique_lock lock(mutex_);
        
        for (auto& col : columns_) {
            col->clear();
        }
        for (auto& [_, idx] : indices_) {
            idx->clear();
        }
    }
    
    SharedPtr<Table> slice(size_t start, size_t length) const {
        std::shared_lock lock(mutex_);
        
        auto result = std::make_shared<Table>(schema_);
        for (size_t i = 0; i < columns_.size(); ++i) {
            result->columns_[i] = columns_[i]->slice(start, length);
        }
        return result;
    }

private:
    TableSchema schema_;
    Vector<SharedPtr<IColumn>> columns_;
    std::unordered_map<String, size_t> columnMap_;
    std::unordered_map<String, SharedPtr<IIndex>> indices_;
    std::unordered_map<String, Vector<SharedPtr<IIndex>>> columnIndices_;
    mutable std::shared_mutex mutex_;
    
    void updateIndices(const Row& row, size_t rowIdx) {
        for (size_t i = 0; i < schema_.columns.size(); ++i) {
            const auto& colName = schema_.columns[i].name;
            auto it = columnIndices_.find(colName);
            if (it != columnIndices_.end()) {
                for (auto& idx : it->second) {
                    idx->insert(row[i], rowIdx);
                }
            }
        }
    }
};

}

#endif
