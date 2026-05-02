#ifndef FLASHDB_COMMON_H
#define FLASHDB_COMMON_H

#include <cstdint>
#include <string>
#include <vector>
#include <memory>
#include <optional>
#include <variant>
#include <functional>
#include <chrono>
#include <ctime>
#include <cmath>

namespace flashdb {

using i8 = int8_t;
using i16 = int16_t;
using i32 = int32_t;
using i64 = int64_t;
using u8 = uint8_t;
using u16 = uint16_t;
using u32 = uint32_t;
using u64 = uint64_t;
using f32 = float;
using f64 = double;
using String = std::string;
using StringView = std::string_view;

template<typename T>
using Vector = std::vector<T>;

template<typename T>
using SharedPtr = std::shared_ptr<T>;

template<typename T>
using UniquePtr = std::unique_ptr<T>;

template<typename T>
using Optional = std::optional<T>;

using StatusCode = i32;

namespace Status {
    constexpr StatusCode OK = 0;
    constexpr StatusCode ERROR = -1;
    constexpr StatusCode NOT_FOUND = -2;
    constexpr StatusCode ALREADY_EXISTS = -3;
    constexpr StatusCode INVALID_ARGUMENT = -4;
    constexpr StatusCode OUT_OF_MEMORY = -5;
    constexpr StatusCode IO_ERROR = -6;
    constexpr StatusCode PARSE_ERROR = -7;
    constexpr StatusCode TYPE_ERROR = -8;
    constexpr StatusCode NOT_IMPLEMENTED = -9;
}

class Status {
public:
    Status() : code_(Status::OK) {}
    Status(StatusCode code, const String& message = "") 
        : code_(code), message_(message) {}
    
    static Status OK() { return Status(Status::OK); }
    static Status Error(const String& msg) { return Status(Status::ERROR, msg); }
    static Status NotFound(const String& msg) { return Status(Status::NOT_FOUND, msg); }
    static Status AlreadyExists(const String& msg) { return Status(Status::ALREADY_EXISTS, msg); }
    static Status InvalidArgument(const String& msg) { return Status(Status::INVALID_ARGUMENT, msg); }
    static Status ParseError(const String& msg) { return Status(Status::PARSE_ERROR, msg); }
    static Status TypeError(const String& msg) { return Status(Status::TYPE_ERROR, msg); }
    
    bool ok() const { return code_ == Status::OK; }
    bool isError() const { return code_ != Status::OK; }
    StatusCode code() const { return code_; }
    const String& message() const { return message_; }
    
private:
    StatusCode code_;
    String message_;
};

enum class DataType : u8 {
    NULL_TYPE,
    INT8,
    INT16,
    INT32,
    INT64,
    UINT8,
    UINT16,
    UINT32,
    UINT64,
    FLOAT32,
    FLOAT64,
    BOOLEAN,
    STRING,
    DATE,
    DATETIME,
    BINARY
};

struct Date {
    i32 year;
    u8 month;
    u8 day;
    
    Date() : year(0), month(0), day(0) {}
    Date(i32 y, u8 m, u8 d) : year(y), month(m), day(d) {}
    
    bool operator==(const Date& other) const {
        return year == other.year && month == other.month && day == other.day;
    }
};

struct DateTime {
    i32 year;
    u8 month;
    u8 day;
    u8 hour;
    u8 minute;
    u8 second;
    u32 microsecond;
    
    DateTime() : year(0), month(0), day(0), hour(0), minute(0), second(0), microsecond(0) {}
    DateTime(i32 y, u8 m, u8 d, u8 h = 0, u8 min = 0, u8 s = 0, u32 us = 0)
        : year(y), month(m), day(d), hour(h), minute(min), second(s), microsecond(us) {}
    
    bool operator==(const DateTime& other) const {
        return year == other.year && month == other.month && day == other.day &&
               hour == other.hour && minute == other.minute && second == other.second &&
               microsecond == other.microsecond;
    }
};

using ValueVariant = std::variant<
    std::nullptr_t,
    i8, i16, i32, i64,
    u8, u16, u32, u64,
    f32, f64,
    bool,
    String,
    Date,
    DateTime,
    Vector<u8>
>;

class Value {
public:
    Value() : value_(nullptr), type_(DataType::NULL_TYPE) {}
    
    explicit Value(i8 v) : value_(v), type_(DataType::INT8) {}
    explicit Value(i16 v) : value_(v), type_(DataType::INT16) {}
    explicit Value(i32 v) : value_(v), type_(DataType::INT32) {}
    explicit Value(i64 v) : value_(v), type_(DataType::INT64) {}
    explicit Value(u8 v) : value_(v), type_(DataType::UINT8) {}
    explicit Value(u16 v) : value_(v), type_(DataType::UINT16) {}
    explicit Value(u32 v) : value_(v), type_(DataType::UINT32) {}
    explicit Value(u64 v) : value_(v), type_(DataType::UINT64) {}
    explicit Value(f32 v) : value_(v), type_(DataType::FLOAT32) {}
    explicit Value(f64 v) : value_(v), type_(DataType::FLOAT64) {}
    explicit Value(bool v) : value_(v), type_(DataType::BOOLEAN) {}
    explicit Value(const String& v) : value_(v), type_(DataType::STRING) {}
    explicit Value(const char* v) : value_(String(v)), type_(DataType::STRING) {}
    explicit Value(const Date& v) : value_(v), type_(DataType::DATE) {}
    explicit Value(const DateTime& v) : value_(v), type_(DataType::DATETIME) {}
    explicit Value(const Vector<u8>& v) : value_(v), type_(DataType::BINARY) {}
    
    DataType type() const { return type_; }
    bool isNull() const { return type_ == DataType::NULL_TYPE; }
    
    template<typename T>
    Optional<T> get() const {
        if (const T* v = std::get_if<T>(&value_)) {
            return *v;
        }
        return std::nullopt;
    }
    
    String toString() const;
    i64 toInt64() const;
    f64 toFloat64() const;
    bool toBool() const;
    
    bool operator==(const Value& other) const;
    bool operator!=(const Value& other) const { return !(*this == other); }
    
    static Value Null() { return Value(); }
    
private:
    ValueVariant value_;
    DataType type_;
};

using Row = Vector<Value>;

struct ColumnSchema {
    String name;
    DataType type;
    bool nullable;
    String defaultValue;
    bool isPrimaryKey;
    bool isIndexed;
    String comment;
    
    ColumnSchema() 
        : type(DataType::INT32), nullable(true), isPrimaryKey(false), isIndexed(false) {}
    
    ColumnSchema(const String& n, DataType t, bool null = true, 
                 const String& def = "", bool pk = false, bool idx = false)
        : name(n), type(t), nullable(null), defaultValue(def),
          isPrimaryKey(pk), isIndexed(idx) {}
};

struct TableSchema {
    String name;
    Vector<ColumnSchema> columns;
    Vector<String> primaryKeys;
    String comment;
    
    TableSchema() {}
    explicit TableSchema(const String& n) : name(n) {}
    
    i32 getColumnIndex(const String& colName) const {
        for (size_t i = 0; i < columns.size(); ++i) {
            if (columns[i].name == colName) {
                return static_cast<i32>(i);
            }
        }
        return -1;
    }
    
    Optional<ColumnSchema> getColumn(const String& colName) const {
        for (const auto& col : columns) {
            if (col.name == colName) {
                return col;
            }
        }
        return std::nullopt;
    }
};

class Timer {
public:
    Timer() : start_(std::chrono::high_resolution_clock::now()) {}
    
    void reset() { start_ = std::chrono::high_resolution_clock::now(); }
    
    u64 elapsedNanoseconds() const {
        auto now = std::chrono::high_resolution_clock::now();
        return std::chrono::duration_cast<std::chrono::nanoseconds>(now - start_).count();
    }
    
    u64 elapsedMicroseconds() const { return elapsedNanoseconds() / 1000; }
    u64 elapsedMilliseconds() const { return elapsedNanoseconds() / 1000000; }
    double elapsedSeconds() const { return elapsedNanoseconds() / 1e9; }

private:
    std::chrono::high_resolution_clock::time_point start_;
};

inline String escapeSQLString(const String& s) {
    String result;
    result.reserve(s.size() * 2);
    for (char c : s) {
        switch (c) {
            case '\'':
                result += "''";
                break;
            case '\\':
                result += "\\\\";
                break;
            case '\0':
                result += "\\0";
                break;
            case '\n':
                result += "\\n";
                break;
            case '\r':
                result += "\\r";
                break;
            case '\t':
                result += "\\t";
                break;
            case '\032':
                result += "\\Z";
                break;
            default:
                result += c;
        }
    }
    return result;
}

inline String escapeRegexSpecialChars(const String& s) {
    String result;
    result.reserve(s.size() * 2);
    for (char c : s) {
        switch (c) {
            case '.':
            case '^':
            case '$':
            case '*':
            case '+':
            case '?':
            case '(':
            case ')':
            case '[':
            case ']':
            case '{':
            case '}':
            case '|':
            case '\\':
            case '-':
                result += '\\';
                result += c;
                break;
            default:
                result += c;
        }
    }
    return result;
}

}

#endif
