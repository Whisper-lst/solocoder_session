#ifndef FLASHDB_COLUMN_H
#define FLASHDB_COLUMN_H

#include "flashdb/core/Common.h"
#include <cstring>
#include <algorithm>

namespace flashdb {

class IColumn {
public:
    virtual ~IColumn() = default;
    
    virtual DataType type() const = 0;
    virtual size_t size() const = 0;
    virtual size_t byteSize() const = 0;
    virtual bool isFixedSize() const = 0;
    virtual size_t valueSize() const = 0;
    
    virtual Value getValue(size_t idx) const = 0;
    virtual void setValue(size_t idx, const Value& val) = 0;
    virtual void appendValue(const Value& val) = 0;
    virtual void insertValue(size_t idx, const Value& val) = 0;
    virtual void removeValue(size_t idx) = 0;
    
    virtual void reserve(size_t capacity) = 0;
    virtual void resize(size_t newSize) = 0;
    virtual void clear() = 0;
    
    virtual SharedPtr<IColumn> clone() const = 0;
    virtual SharedPtr<IColumn> slice(size_t start, size_t length) const = 0;
    
    virtual bool isNullAt(size_t idx) const = 0;
    virtual void setNullAt(size_t idx) = 0;
    virtual const Vector<bool>& nullMask() const = 0;
};

template<typename T>
class FixedSizeColumn : public IColumn {
public:
    FixedSizeColumn(DataType type, bool nullable = true)
        : type_(type), nullable_(nullable) {}
    
    DataType type() const override { return type_; }
    size_t size() const override { return data_.size(); }
    size_t byteSize() const override { return data_.size() * sizeof(T) + nullMask_.size(); }
    bool isFixedSize() const override { return true; }
    size_t valueSize() const override { return sizeof(T); }
    
    Value getValue(size_t idx) const override {
        if (idx >= data_.size() || isNullAt(idx)) {
            return Value::Null();
        }
        return Value(data_[idx]);
    }
    
    void setValue(size_t idx, const Value& val) override {
        if (val.isNull()) {
            setNullAt(idx);
            return;
        }
        auto v = val.get<T>();
        if (v) {
            data_[idx] = *v;
            if (nullable_ && idx < nullMask_.size()) {
                nullMask_[idx] = false;
            }
        }
    }
    
    void appendValue(const Value& val) override {
        if (val.isNull()) {
            data_.push_back(T{});
            if (nullable_) {
                nullMask_.push_back(true);
            }
            return;
        }
        auto v = val.get<T>();
        if (v) {
            data_.push_back(*v);
            if (nullable_) {
                nullMask_.push_back(false);
            }
        } else {
            data_.push_back(T{});
            if (nullable_) {
                nullMask_.push_back(true);
            }
        }
    }
    
    void insertValue(size_t idx, const Value& val) override {
        if (idx > data_.size()) idx = data_.size();
        
        if (val.isNull()) {
            data_.insert(data_.begin() + idx, T{});
            if (nullable_) {
                nullMask_.insert(nullMask_.begin() + idx, true);
            }
            return;
        }
        
        auto v = val.get<T>();
        if (v) {
            data_.insert(data_.begin() + idx, *v);
            if (nullable_) {
                nullMask_.insert(nullMask_.begin() + idx, false);
            }
        } else {
            data_.insert(data_.begin() + idx, T{});
            if (nullable_) {
                nullMask_.insert(nullMask_.begin() + idx, true);
            }
        }
    }
    
    void removeValue(size_t idx) override {
        if (idx < data_.size()) {
            data_.erase(data_.begin() + idx);
            if (nullable_ && idx < nullMask_.size()) {
                nullMask_.erase(nullMask_.begin() + idx);
            }
        }
    }
    
    void reserve(size_t capacity) override {
        data_.reserve(capacity);
        if (nullable_) {
            nullMask_.reserve(capacity);
        }
    }
    
    void resize(size_t newSize) override {
        data_.resize(newSize);
        if (nullable_) {
            nullMask_.resize(newSize, true);
        }
    }
    
    void clear() override {
        data_.clear();
        nullMask_.clear();
    }
    
    SharedPtr<IColumn> clone() const override {
        auto col = std::make_shared<FixedSizeColumn<T>>(type_, nullable_);
        col->data_ = data_;
        col->nullMask_ = nullMask_;
        return col;
    }
    
    SharedPtr<IColumn> slice(size_t start, size_t length) const override {
        auto col = std::make_shared<FixedSizeColumn<T>>(type_, nullable_);
        if (start < data_.size()) {
            size_t end = std::min(start + length, data_.size());
            col->data_.assign(data_.begin() + start, data_.begin() + end);
            if (nullable_) {
                col->nullMask_.assign(nullMask_.begin() + start, nullMask_.begin() + end);
            }
        }
        return col;
    }
    
    bool isNullAt(size_t idx) const override {
        if (!nullable_) return false;
        return idx < nullMask_.size() ? nullMask_[idx] : true;
    }
    
    void setNullAt(size_t idx) override {
        if (nullable_ && idx < nullMask_.size()) {
            nullMask_[idx] = true;
        }
    }
    
    const Vector<bool>& nullMask() const override { return nullMask_; }
    
    const T* rawData() const { return data_.data(); }
    T* rawData() { return data_.data(); }

private:
    DataType type_;
    bool nullable_;
    Vector<T> data_;
    Vector<bool> nullMask_;
};

class StringColumn : public IColumn {
public:
    StringColumn(bool nullable = true)
        : nullable_(nullable) {}
    
    DataType type() const override { return DataType::STRING; }
    size_t size() const override { return offsets_.size(); }
    size_t byteSize() const override { 
        return data_.size() + offsets_.size() * sizeof(size_t) + nullMask_.size(); 
    }
    bool isFixedSize() const override { return false; }
    size_t valueSize() const override { return 0; }
    
    Value getValue(size_t idx) const override {
        if (idx >= offsets_.size() || isNullAt(idx)) {
            return Value::Null();
        }
        size_t start = (idx == 0) ? 0 : offsets_[idx - 1];
        size_t len = offsets_[idx] - start;
        return Value(String(reinterpret_cast<const char*>(data_.data() + start), len));
    }
    
    void setValue(size_t idx, const Value& val) override {
        if (val.isNull()) {
            setNullAt(idx);
            return;
        }
        auto v = val.get<String>();
        if (v) {
            if (idx >= offsets_.size()) return;
            
            size_t start = (idx == 0) ? 0 : offsets_[idx - 1];
            size_t oldLen = offsets_[idx] - start;
            size_t newLen = v->size();
            
            if (newLen == oldLen) {
                std::memcpy(data_.data() + start, v->data(), newLen);
            } else {
                Vector<u8> newData;
                newData.reserve(data_.size() - oldLen + newLen);
                
                newData.insert(newData.end(), data_.begin(), data_.begin() + start);
                newData.insert(newData.end(), v->begin(), v->end());
                newData.insert(newData.end(), data_.begin() + start + oldLen, data_.end());
                data_ = std::move(newData);
                
                i64 diff = static_cast<i64>(newLen) - static_cast<i64>(oldLen);
                for (size_t i = idx; i < offsets_.size(); ++i) {
                    offsets_[i] = static_cast<size_t>(static_cast<i64>(offsets_[i]) + diff);
                }
            }
            
            if (nullable_ && idx < nullMask_.size()) {
                nullMask_[idx] = false;
            }
        }
    }
    
    void appendValue(const Value& val) override {
        if (val.isNull()) {
            size_t lastOffset = offsets_.empty() ? 0 : offsets_.back();
            offsets_.push_back(lastOffset);
            if (nullable_) {
                nullMask_.push_back(true);
            }
            return;
        }
        
        auto v = val.get<String>();
        if (v) {
            data_.insert(data_.end(), v->begin(), v->end());
            offsets_.push_back(data_.size());
            if (nullable_) {
                nullMask_.push_back(false);
            }
        } else {
            size_t lastOffset = offsets_.empty() ? 0 : offsets_.back();
            offsets_.push_back(lastOffset);
            if (nullable_) {
                nullMask_.push_back(true);
            }
        }
    }
    
    void insertValue(size_t idx, const Value& val) override {
        if (idx > offsets_.size()) idx = offsets_.size();
        
        if (val.isNull()) {
            size_t insertOffset = (idx == 0) ? 0 : offsets_[idx - 1];
            offsets_.insert(offsets_.begin() + idx, insertOffset);
            if (nullable_) {
                nullMask_.insert(nullMask_.begin() + idx, true);
            }
            return;
        }
        
        auto v = val.get<String>();
        if (v) {
            size_t insertPos = (idx == 0) ? 0 : offsets_[idx - 1];
            data_.insert(data_.begin() + insertPos, v->begin(), v->end());
            
            size_t newOffset = insertPos + v->size();
            offsets_.insert(offsets_.begin() + idx, newOffset);
            
            for (size_t i = idx + 1; i < offsets_.size(); ++i) {
                offsets_[i] += v->size();
            }
            
            if (nullable_) {
                nullMask_.insert(nullMask_.begin() + idx, false);
            }
        }
    }
    
    void removeValue(size_t idx) override {
        if (idx >= offsets_.size()) return;
        
        size_t start = (idx == 0) ? 0 : offsets_[idx - 1];
        size_t len = offsets_[idx] - start;
        
        if (len > 0) {
            data_.erase(data_.begin() + start, data_.begin() + start + len);
        }
        
        for (size_t i = idx + 1; i < offsets_.size(); ++i) {
            offsets_[i] -= len;
        }
        offsets_.erase(offsets_.begin() + idx);
        
        if (nullable_ && idx < nullMask_.size()) {
            nullMask_.erase(nullMask_.begin() + idx);
        }
    }
    
    void reserve(size_t capacity) override {
        offsets_.reserve(capacity);
        if (nullable_) {
            nullMask_.reserve(capacity);
        }
    }
    
    void resize(size_t newSize) override {
        if (newSize > offsets_.size()) {
            size_t lastOffset = offsets_.empty() ? 0 : offsets_.back();
            while (offsets_.size() < newSize) {
                offsets_.push_back(lastOffset);
                if (nullable_) {
                    nullMask_.push_back(true);
                }
            }
        } else if (newSize < offsets_.size()) {
            if (newSize > 0) {
                size_t keepSize = offsets_[newSize - 1];
                data_.resize(keepSize);
            } else {
                data_.clear();
            }
            offsets_.resize(newSize);
            if (nullable_) {
                nullMask_.resize(newSize);
            }
        }
    }
    
    void clear() override {
        data_.clear();
        offsets_.clear();
        nullMask_.clear();
    }
    
    SharedPtr<IColumn> clone() const override {
        auto col = std::make_shared<StringColumn>(nullable_);
        col->data_ = data_;
        col->offsets_ = offsets_;
        col->nullMask_ = nullMask_;
        return col;
    }
    
    SharedPtr<IColumn> slice(size_t start, size_t length) const override {
        auto col = std::make_shared<StringColumn>(nullable_);
        if (start >= offsets_.size()) return col;
        
        size_t end = std::min(start + length, offsets_.size());
        
        size_t dataStart = (start == 0) ? 0 : offsets_[start - 1];
        size_t dataEnd = offsets_[end - 1];
        
        col->data_.assign(data_.begin() + dataStart, data_.begin() + dataEnd);
        
        col->offsets_.reserve(end - start);
        for (size_t i = start; i < end; ++i) {
            col->offsets_.push_back(offsets_[i] - dataStart);
        }
        
        if (nullable_) {
            col->nullMask_.assign(nullMask_.begin() + start, nullMask_.begin() + end);
        }
        
        return col;
    }
    
    bool isNullAt(size_t idx) const override {
        if (!nullable_) return false;
        return idx < nullMask_.size() ? nullMask_[idx] : true;
    }
    
    void setNullAt(size_t idx) override {
        if (nullable_ && idx < nullMask_.size()) {
            nullMask_[idx] = true;
        }
    }
    
    const Vector<bool>& nullMask() const override { return nullMask_; }

private:
    bool nullable_;
    Vector<u8> data_;
    Vector<size_t> offsets_;
    Vector<bool> nullMask_;
};

class ColumnFactory {
public:
    static SharedPtr<IColumn> createColumn(DataType type, bool nullable = true) {
        switch (type) {
            case DataType::INT8:
                return std::make_shared<FixedSizeColumn<i8>>(DataType::INT8, nullable);
            case DataType::INT16:
                return std::make_shared<FixedSizeColumn<i16>>(DataType::INT16, nullable);
            case DataType::INT32:
                return std::make_shared<FixedSizeColumn<i32>>(DataType::INT32, nullable);
            case DataType::INT64:
                return std::make_shared<FixedSizeColumn<i64>>(DataType::INT64, nullable);
            case DataType::UINT8:
                return std::make_shared<FixedSizeColumn<u8>>(DataType::UINT8, nullable);
            case DataType::UINT16:
                return std::make_shared<FixedSizeColumn<u16>>(DataType::UINT16, nullable);
            case DataType::UINT32:
                return std::make_shared<FixedSizeColumn<u32>>(DataType::UINT32, nullable);
            case DataType::UINT64:
                return std::make_shared<FixedSizeColumn<u64>>(DataType::UINT64, nullable);
            case DataType::FLOAT32:
                return std::make_shared<FixedSizeColumn<f32>>(DataType::FLOAT32, nullable);
            case DataType::FLOAT64:
                return std::make_shared<FixedSizeColumn<f64>>(DataType::FLOAT64, nullable);
            case DataType::BOOLEAN:
                return std::make_shared<FixedSizeColumn<bool>>(DataType::BOOLEAN, nullable);
            case DataType::DATE:
                return std::make_shared<FixedSizeColumn<Date>>(DataType::DATE, nullable);
            case DataType::DATETIME:
                return std::make_shared<FixedSizeColumn<DateTime>>(DataType::DATETIME, nullable);
            case DataType::STRING:
                return std::make_shared<StringColumn>(nullable);
            case DataType::BINARY:
                return std::make_shared<StringColumn>(nullable);
            default:
                return nullptr;
        }
    }
    
    static SharedPtr<IColumn> createColumn(const ColumnSchema& schema) {
        return createColumn(schema.type, schema.nullable);
    }
};

}

#endif
