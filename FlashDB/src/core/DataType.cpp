#include "flashdb/core/Common.h"
#include <sstream>
#include <iomanip>
#include <ctime>

namespace flashdb {

String Value::toString() const {
    switch (type_) {
        case DataType::NULL_TYPE:
            return "NULL";
        case DataType::INT8:
            return std::to_string(std::get<i8>(value_));
        case DataType::INT16:
            return std::to_string(std::get<i16>(value_));
        case DataType::INT32:
            return std::to_string(std::get<i32>(value_));
        case DataType::INT64:
            return std::to_string(std::get<i64>(value_));
        case DataType::UINT8:
            return std::to_string(std::get<u8>(value_));
        case DataType::UINT16:
            return std::to_string(std::get<u16>(value_));
        case DataType::UINT32:
            return std::to_string(std::get<u32>(value_));
        case DataType::UINT64:
            return std::to_string(std::get<u64>(value_));
        case DataType::FLOAT32: {
            std::ostringstream oss;
            oss << std::setprecision(15) << std::get<f32>(value_);
            return oss.str();
        }
        case DataType::FLOAT64: {
            std::ostringstream oss;
            oss << std::setprecision(17) << std::get<f64>(value_);
            return oss.str();
        }
        case DataType::BOOLEAN:
            return std::get<bool>(value_) ? "true" : "false";
        case DataType::STRING:
            return std::get<String>(value_);
        case DataType::DATE: {
            const auto& d = std::get<Date>(value_);
            std::ostringstream oss;
            oss << std::setfill('0') << std::setw(4) << d.year << "-"
                << std::setw(2) << static_cast<i32>(d.month) << "-"
                << std::setw(2) << static_cast<i32>(d.day);
            return oss.str();
        }
        case DataType::DATETIME: {
            const auto& dt = std::get<DateTime>(value_);
            std::ostringstream oss;
            oss << std::setfill('0') << std::setw(4) << dt.year << "-"
                << std::setw(2) << static_cast<i32>(dt.month) << "-"
                << std::setw(2) << static_cast<i32>(dt.day) << " "
                << std::setw(2) << static_cast<i32>(dt.hour) << ":"
                << std::setw(2) << static_cast<i32>(dt.minute) << ":"
                << std::setw(2) << static_cast<i32>(dt.second);
            if (dt.microsecond > 0) {
                oss << "." << std::setw(6) << dt.microsecond;
            }
            return oss.str();
        }
        case DataType::BINARY: {
            const auto& bin = std::get<Vector<u8>>(value_);
            std::ostringstream oss;
            oss << "0x";
            for (u8 b : bin) {
                oss << std::hex << std::setfill('0') << std::setw(2) 
                    << static_cast<i32>(b);
            }
            return oss.str();
        }
        default:
            return "UNKNOWN";
    }
}

i64 Value::toInt64() const {
    switch (type_) {
        case DataType::INT8: return static_cast<i64>(std::get<i8>(value_));
        case DataType::INT16: return static_cast<i64>(std::get<i16>(value_));
        case DataType::INT32: return static_cast<i64>(std::get<i32>(value_));
        case DataType::INT64: return std::get<i64>(value_);
        case DataType::UINT8: return static_cast<i64>(std::get<u8>(value_));
        case DataType::UINT16: return static_cast<i64>(std::get<u16>(value_));
        case DataType::UINT32: return static_cast<i64>(std::get<u32>(value_));
        case DataType::UINT64: return static_cast<i64>(std::get<u64>(value_));
        case DataType::FLOAT32: return static_cast<i64>(std::get<f32>(value_));
        case DataType::FLOAT64: return static_cast<i64>(std::get<f64>(value_));
        case DataType::BOOLEAN: return std::get<bool>(value_) ? 1 : 0;
        case DataType::STRING: {
            const auto& s = std::get<String>(value_);
            try {
                return std::stoll(s);
            } catch (...) {
                return 0;
            }
        }
        default:
            return 0;
    }
}

f64 Value::toFloat64() const {
    switch (type_) {
        case DataType::INT8: return static_cast<f64>(std::get<i8>(value_));
        case DataType::INT16: return static_cast<f64>(std::get<i16>(value_));
        case DataType::INT32: return static_cast<f64>(std::get<i32>(value_));
        case DataType::INT64: return static_cast<f64>(std::get<i64>(value_));
        case DataType::UINT8: return static_cast<f64>(std::get<u8>(value_));
        case DataType::UINT16: return static_cast<f64>(std::get<u16>(value_));
        case DataType::UINT32: return static_cast<f64>(std::get<u32>(value_));
        case DataType::UINT64: return static_cast<f64>(std::get<u64>(value_));
        case DataType::FLOAT32: return static_cast<f64>(std::get<f32>(value_));
        case DataType::FLOAT64: return std::get<f64>(value_);
        case DataType::BOOLEAN: return std::get<bool>(value_) ? 1.0 : 0.0;
        case DataType::STRING: {
            const auto& s = std::get<String>(value_);
            try {
                return std::stod(s);
            } catch (...) {
                return 0.0;
            }
        }
        default:
            return 0.0;
    }
}

bool Value::toBool() const {
    if (isNull()) return false;
    
    switch (type_) {
        case DataType::BOOLEAN:
            return std::get<bool>(value_);
        case DataType::STRING: {
            const auto& s = std::get<String>(value_);
            return s == "true" || s == "TRUE" || s == "1" || s == "yes";
        }
        default:
            return toInt64() != 0;
    }
}

bool Value::operator==(const Value& other) const {
    if (type_ != other.type_) return false;
    return value_ == other.value_;
}

}
