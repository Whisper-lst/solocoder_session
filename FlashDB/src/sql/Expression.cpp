#include "flashdb/sql/Expression.h"
#include <sstream>
#include <cmath>
#include <regex>

namespace flashdb {

Value ExpressionEvaluator::evaluateUnary(UnaryOp op, const Value& val) {
    if (val.isNull()) return Value::Null();
    
    switch (op) {
        case UnaryOp::NOT:
            return Value(!val.toBool());
        case UnaryOp::NEGATE:
            return Value(-val.toFloat64());
        case UnaryOp::IS_NULL:
            return Value(val.isNull());
        case UnaryOp::IS_NOT_NULL:
            return Value(!val.isNull());
        default:
            return Value::Null();
    }
}

i32 ExpressionEvaluator::compareValues(const Value& a, const Value& b) {
    if (a.isNull() && b.isNull()) return 0;
    if (a.isNull()) return -1;
    if (b.isNull()) return 1;
    
    if (a.type() == b.type()) {
        switch (a.type()) {
            case DataType::STRING:
                return a.get<String>()->compare(*b.get<String>());
            case DataType::BOOLEAN:
                return (a.get<bool>().value() == b.get<bool>().value()) ? 0 :
                       (a.get<bool>().value() ? 1 : -1);
            case DataType::DATE: {
                const auto& da = *a.get<Date>();
                const auto& db = *b.get<Date>();
                if (da.year != db.year) return da.year < db.year ? -1 : 1;
                if (da.month != db.month) return da.month < db.month ? -1 : 1;
                return da.day < db.day ? -1 : (da.day == db.day ? 0 : 1);
            }
            case DataType::DATETIME: {
                const auto& dta = *a.get<DateTime>();
                const auto& dtb = *b.get<DateTime>();
                if (dta.year != dtb.year) return dta.year < dtb.year ? -1 : 1;
                if (dta.month != dtb.month) return dta.month < dtb.month ? -1 : 1;
                if (dta.day != dtb.day) return dta.day < dtb.day ? -1 : 1;
                if (dta.hour != dtb.hour) return dta.hour < dtb.hour ? -1 : 1;
                if (dta.minute != dtb.minute) return dta.minute < dtb.minute ? -1 : 1;
                if (dta.second != dtb.second) return dta.second < dtb.second ? -1 : 1;
                return dta.microsecond < dtb.microsecond ? -1 : 
                       (dta.microsecond == dtb.microsecond ? 0 : 1);
            }
            default:
                break;
        }
    }
    
    f64 fa = a.toFloat64();
    f64 fb = b.toFloat64();
    if (std::abs(fa - fb) < 1e-10) return 0;
    return fa < fb ? -1 : 1;
}

bool ExpressionEvaluator::compare(const Value& a, const Value& b, BinaryOp op) {
    i32 cmp = compareValues(a, b);
    switch (op) {
        case BinaryOp::EQ: return cmp == 0;
        case BinaryOp::NE: return cmp != 0;
        case BinaryOp::LT: return cmp < 0;
        case BinaryOp::LE: return cmp <= 0;
        case BinaryOp::GT: return cmp > 0;
        case BinaryOp::GE: return cmp >= 0;
        default: return false;
    }
}

Value ExpressionEvaluator::evaluateBinary(BinaryOp op, const Value& a, const Value& b) {
    if (a.isNull() || b.isNull()) {
        switch (op) {
            case BinaryOp::AND:
                return Value(a.toBool() && b.toBool());
            case BinaryOp::OR:
                return Value(a.toBool() || b.toBool());
            default:
                return Value::Null();
        }
    }
    
    switch (op) {
        case BinaryOp::EQ:
            return Value(compare(a, b, BinaryOp::EQ));
        case BinaryOp::NE:
            return Value(compare(a, b, BinaryOp::NE));
        case BinaryOp::LT:
            return Value(compare(a, b, BinaryOp::LT));
        case BinaryOp::LE:
            return Value(compare(a, b, BinaryOp::LE));
        case BinaryOp::GT:
            return Value(compare(a, b, BinaryOp::GT));
        case BinaryOp::GE:
            return Value(compare(a, b, BinaryOp::GE));
        case BinaryOp::AND:
            return Value(a.toBool() && b.toBool());
        case BinaryOp::OR:
            return Value(a.toBool() || b.toBool());
        case BinaryOp::ADD:
            return Value(a.toFloat64() + b.toFloat64());
        case BinaryOp::SUB:
            return Value(a.toFloat64() - b.toFloat64());
        case BinaryOp::MUL:
            return Value(a.toFloat64() * b.toFloat64());
        case BinaryOp::DIV: {
            f64 fb = b.toFloat64();
            if (std::abs(fb) < 1e-10) return Value::Null();
            return Value(a.toFloat64() / fb);
        }
        case BinaryOp::MOD: {
            f64 fb = b.toFloat64();
            if (std::abs(fb) < 1e-10) return Value::Null();
            return Value(std::fmod(a.toFloat64(), fb));
        }
        case BinaryOp::LIKE: {
            auto sa = a.get<String>();
            auto sb = b.get<String>();
            if (!sa || !sb) return Value(false);
            
            String pattern = *sb;
            String regexPattern;
            
            regexPattern += "^";
            
            for (size_t i = 0; i < pattern.size(); ++i) {
                char c = pattern[i];
                if (c == '%') {
                    regexPattern += ".*";
                } else if (c == '_') {
                    regexPattern += ".";
                } else if (c == '\\' && i + 1 < pattern.size()) {
                    char next = pattern[++i];
                    if (next == '%' || next == '_' || next == '\\') {
                        regexPattern += escapeRegexSpecialChars(String(1, next));
                    } else {
                        regexPattern += escapeRegexSpecialChars(String(1, next));
                    }
                } else {
                    regexPattern += escapeRegexSpecialChars(String(1, c));
                }
            }
            
            regexPattern += "$";
            
            try {
                std::regex re(regexPattern, std::regex::icase);
                return Value(std::regex_match(*sa, re));
            } catch (...) {
                return Value(false);
            }
        }
        default:
            return Value::Null();
    }
}

Value UnaryExpression::evaluate(const Row& row, const TableSchema& schema) const {
    Value val = operand_->evaluate(row, schema);
    return ExpressionEvaluator::evaluateUnary(op_, val);
}

String UnaryExpression::toString() const {
    String opStr;
    switch (op_) {
        case UnaryOp::NOT: opStr = "NOT "; break;
        case UnaryOp::NEGATE: opStr = "-"; break;
        case UnaryOp::IS_NULL: return operand_->toString() + " IS NULL";
        case UnaryOp::IS_NOT_NULL: return operand_->toString() + " IS NOT NULL";
    }
    return opStr + operand_->toString();
}

Value BinaryExpression::evaluate(const Row& row, const TableSchema& schema) const {
    Value leftVal = left_->evaluate(row, schema);
    Value rightVal = right_->evaluate(row, schema);
    return ExpressionEvaluator::evaluateBinary(op_, leftVal, rightVal);
}

String BinaryExpression::toString() const {
    String opStr;
    switch (op_) {
        case BinaryOp::EQ: opStr = " = "; break;
        case BinaryOp::NE: opStr = " != "; break;
        case BinaryOp::LT: opStr = " < "; break;
        case BinaryOp::LE: opStr = " <= "; break;
        case BinaryOp::GT: opStr = " > "; break;
        case BinaryOp::GE: opStr = " >= "; break;
        case BinaryOp::AND: opStr = " AND "; break;
        case BinaryOp::OR: opStr = " OR "; break;
        case BinaryOp::ADD: opStr = " + "; break;
        case BinaryOp::SUB: opStr = " - "; break;
        case BinaryOp::MUL: opStr = " * "; break;
        case BinaryOp::DIV: opStr = " / "; break;
        case BinaryOp::MOD: opStr = " % "; break;
        case BinaryOp::LIKE: opStr = " LIKE "; break;
        case BinaryOp::IN: opStr = " IN "; break;
        default: opStr = " ? ";
    }
    return "(" + left_->toString() + opStr + right_->toString() + ")";
}

String AggregateExpression::toString() const {
    String funcStr;
    switch (func_) {
        case AggregateFunc::COUNT: funcStr = "COUNT"; break;
        case AggregateFunc::SUM: funcStr = "SUM"; break;
        case AggregateFunc::AVG: funcStr = "AVG"; break;
        case AggregateFunc::MIN: funcStr = "MIN"; break;
        case AggregateFunc::MAX: funcStr = "MAX"; break;
        case AggregateFunc::FIRST: funcStr = "FIRST"; break;
        case AggregateFunc::LAST: funcStr = "LAST"; break;
    }
    if (distinct_) {
        return funcStr + "(DISTINCT " + (operand_ ? operand_->toString() : "*") + ")";
    }
    return funcStr + "(" + (operand_ ? operand_->toString() : "*") + ")";
}

String FunctionExpression::toString() const {
    String result = funcName_ + "(";
    for (size_t i = 0; i < args_.size(); ++i) {
        if (i > 0) result += ", ";
        result += args_[i]->toString();
    }
    result += ")";
    return result;
}

Value FunctionExpression::evaluate(const Row& row, const TableSchema& schema) const {
    if (funcName_ == "UPPER" || funcName_ == "upper") {
        if (args_.empty()) return Value::Null();
        Value v = args_[0]->evaluate(row, schema);
        if (v.isNull()) return Value::Null();
        auto s = v.get<String>();
        if (!s) return Value::Null();
        String result;
        for (char c : *s) result += static_cast<char>(std::toupper(c));
        return Value(result);
    }
    if (funcName_ == "LOWER" || funcName_ == "lower") {
        if (args_.empty()) return Value::Null();
        Value v = args_[0]->evaluate(row, schema);
        if (v.isNull()) return Value::Null();
        auto s = v.get<String>();
        if (!s) return Value::Null();
        String result;
        for (char c : *s) result += static_cast<char>(std::tolower(c));
        return Value(result);
    }
    if (funcName_ == "LENGTH" || funcName_ == "length") {
        if (args_.empty()) return Value::Null();
        Value v = args_[0]->evaluate(row, schema);
        if (v.isNull()) return Value::Null();
        auto s = v.get<String>();
        if (!s) return Value::Null();
        return Value(static_cast<i64>(s->size()));
    }
    if (funcName_ == "COALESCE" || funcName_ == "coalesce") {
        for (const auto& arg : args_) {
            Value v = arg->evaluate(row, schema);
            if (!v.isNull()) return v;
        }
        return Value::Null();
    }
    if (funcName_ == "IFNULL" || funcName_ == "ifnull") {
        if (args_.size() < 2) return Value::Null();
        Value v = args_[0]->evaluate(row, schema);
        if (!v.isNull()) return v;
        return args_[1]->evaluate(row, schema);
    }
    if (funcName_ == "ROUND" || funcName_ == "round") {
        if (args_.empty()) return Value::Null();
        Value v = args_[0]->evaluate(row, schema);
        if (v.isNull()) return Value::Null();
        return Value(std::round(v.toFloat64()));
    }
    if (funcName_ == "ABS" || funcName_ == "abs") {
        if (args_.empty()) return Value::Null();
        Value v = args_[0]->evaluate(row, schema);
        if (v.isNull()) return Value::Null();
        return Value(std::abs(v.toFloat64()));
    }
    if (funcName_ == "NOW" || funcName_ == "now") {
        auto now = std::chrono::system_clock::now();
        auto time_t = std::chrono::system_clock::to_time_t(now);
        auto duration = now.time_since_epoch();
        auto micros = std::chrono::duration_cast<std::chrono::microseconds>(duration).count() % 1000000;
        
        std::tm tm;
#ifdef _WIN32
        localtime_s(&tm, &time_t);
#else
        localtime_r(&time_t, &tm);
#endif
        
        return Value(DateTime(
            tm.tm_year + 1900,
            static_cast<u8>(tm.tm_mon + 1),
            static_cast<u8>(tm.tm_mday),
            static_cast<u8>(tm.tm_hour),
            static_cast<u8>(tm.tm_min),
            static_cast<u8>(tm.tm_sec),
            static_cast<u32>(micros)
        ));
    }
    if (funcName_ == "CONCAT" || funcName_ == "concat") {
        String result;
        for (const auto& arg : args_) {
            Value v = arg->evaluate(row, schema);
            if (!v.isNull()) {
                result += v.toString();
            }
        }
        return Value(result);
    }
    
    return Value::Null();
}

}
