#ifndef FLASHDB_EXPRESSION_H
#define FLASHDB_EXPRESSION_H

#include "flashdb/core/Common.h"
#include "flashdb/core/Column.h"
#include <memory>
#include <functional>

namespace flashdb {

enum class ExpressionType {
    LITERAL,
    COLUMN,
    UNARY_OP,
    BINARY_OP,
    FUNCTION_CALL,
    AGGREGATE
};

enum class UnaryOp {
    NOT,
    NEGATE,
    IS_NULL,
    IS_NOT_NULL
};

enum class BinaryOp {
    EQ,
    NE,
    LT,
    LE,
    GT,
    GE,
    AND,
    OR,
    ADD,
    SUB,
    MUL,
    DIV,
    MOD,
    LIKE,
    IN
};

enum class AggregateFunc {
    COUNT,
    SUM,
    AVG,
    MIN,
    MAX,
    FIRST,
    LAST
};

class IExpression {
public:
    virtual ~IExpression() = default;
    virtual ExpressionType type() const = 0;
    virtual Value evaluate(const Row& row, const TableSchema& schema) const = 0;
    virtual String toString() const = 0;
    virtual std::shared_ptr<IExpression> clone() const = 0;
};

class LiteralExpression : public IExpression {
public:
    explicit LiteralExpression(const Value& val) : value_(val) {}
    
    ExpressionType type() const override { return ExpressionType::LITERAL; }
    
    Value evaluate(const Row&, const TableSchema&) const override { return value_; }
    
    String toString() const override { return value_.toString(); }
    
    std::shared_ptr<IExpression> clone() const override {
        return std::make_shared<LiteralExpression>(value_);
    }
    
    const Value& value() const { return value_; }

private:
    Value value_;
};

class ColumnExpression : public IExpression {
public:
    explicit ColumnExpression(const String& colName) : colName_(colName), colIndex_(-1) {}
    ColumnExpression(const String& colName, i32 idx) : colName_(colName), colIndex_(idx) {}
    
    ExpressionType type() const override { return ExpressionType::COLUMN; }
    
    Value evaluate(const Row& row, const TableSchema& schema) const override {
        i32 idx = colIndex_;
        if (idx < 0) {
            idx = schema.getColumnIndex(colName_);
        }
        if (idx >= 0 && static_cast<size_t>(idx) < row.size()) {
            return row[idx];
        }
        return Value::Null();
    }
    
    String toString() const override { return colName_; }
    
    std::shared_ptr<IExpression> clone() const override {
        return std::make_shared<ColumnExpression>(colName_, colIndex_);
    }
    
    const String& columnName() const { return colName_; }
    i32 columnIndex() const { return colIndex_; }
    void setColumnIndex(i32 idx) { colIndex_ = idx; }

private:
    String colName_;
    mutable i32 colIndex_;
};

class UnaryExpression : public IExpression {
public:
    UnaryExpression(UnaryOp op, std::shared_ptr<IExpression> operand)
        : op_(op), operand_(operand) {}
    
    ExpressionType type() const override { return ExpressionType::UNARY_OP; }
    
    Value evaluate(const Row& row, const TableSchema& schema) const override;
    
    String toString() const override;
    
    std::shared_ptr<IExpression> clone() const override {
        return std::make_shared<UnaryExpression>(op_, operand_->clone());
    }
    
    UnaryOp op() const { return op_; }
    const std::shared_ptr<IExpression>& operand() const { return operand_; }

private:
    UnaryOp op_;
    std::shared_ptr<IExpression> operand_;
};

class BinaryExpression : public IExpression {
public:
    BinaryExpression(BinaryOp op, std::shared_ptr<IExpression> left,
                     std::shared_ptr<IExpression> right)
        : op_(op), left_(left), right_(right) {}
    
    ExpressionType type() const override { return ExpressionType::BINARY_OP; }
    
    Value evaluate(const Row& row, const TableSchema& schema) const override;
    
    String toString() const override;
    
    std::shared_ptr<IExpression> clone() const override {
        return std::make_shared<BinaryExpression>(op_, left_->clone(), right_->clone());
    }
    
    BinaryOp op() const { return op_; }
    const std::shared_ptr<IExpression>& left() const { return left_; }
    const std::shared_ptr<IExpression>& right() const { return right_; }

private:
    BinaryOp op_;
    std::shared_ptr<IExpression> left_;
    std::shared_ptr<IExpression> right_;
    
    bool compareValues(const Value& a, const Value& b, BinaryOp op) const;
    Value arithmeticValues(const Value& a, const Value& b, BinaryOp op) const;
};

class FunctionExpression : public IExpression {
public:
    FunctionExpression(const String& funcName, const Vector<std::shared_ptr<IExpression>>& args)
        : funcName_(funcName), args_(args) {}
    
    ExpressionType type() const override { return ExpressionType::FUNCTION_CALL; }
    
    Value evaluate(const Row& row, const TableSchema& schema) const override;
    
    String toString() const override;
    
    std::shared_ptr<IExpression> clone() const override {
        Vector<std::shared_ptr<IExpression>> clonedArgs;
        for (const auto& arg : args_) {
            clonedArgs.push_back(arg->clone());
        }
        return std::make_shared<FunctionExpression>(funcName_, clonedArgs);
    }
    
    const String& functionName() const { return funcName_; }
    const Vector<std::shared_ptr<IExpression>>& arguments() const { return args_; }

private:
    String funcName_;
    Vector<std::shared_ptr<IExpression>> args_;
};

class AggregateExpression : public IExpression {
public:
    AggregateExpression(AggregateFunc func, std::shared_ptr<IExpression> operand, bool distinct = false)
        : func_(func), operand_(operand), distinct_(distinct) {}
    
    ExpressionType type() const override { return ExpressionType::AGGREGATE; }
    
    Value evaluate(const Row&, const TableSchema&) const override {
        return Value::Null();
    }
    
    String toString() const override;
    
    std::shared_ptr<IExpression> clone() const override {
        return std::make_shared<AggregateExpression>(
            func_, operand_ ? operand_->clone() : nullptr, distinct_);
    }
    
    AggregateFunc aggregateFunc() const { return func_; }
    const std::shared_ptr<IExpression>& operand() const { return operand_; }
    bool isDistinct() const { return distinct_; }

private:
    AggregateFunc func_;
    std::shared_ptr<IExpression> operand_;
    bool distinct_;
};

class ExpressionEvaluator {
public:
    static Value evaluateUnary(UnaryOp op, const Value& val);
    static Value evaluateBinary(BinaryOp op, const Value& a, const Value& b);
    static bool compare(const Value& a, const Value& b, BinaryOp op);
    static i32 compareValues(const Value& a, const Value& b);
};

class IFilter {
public:
    virtual ~IFilter() = default;
    virtual bool match(size_t rowIdx, const Vector<SharedPtr<IColumn>>& columns) const = 0;
    virtual Vector<bool> filter(const Vector<SharedPtr<IColumn>>& columns) const = 0;
};

class ExpressionFilter : public IFilter {
public:
    ExpressionFilter(std::shared_ptr<IExpression> expr, const TableSchema& schema)
        : expr_(expr), schema_(schema) {}
    
    bool match(size_t rowIdx, const Vector<SharedPtr<IColumn>>& columns) const override {
        Row row;
        row.reserve(columns.size());
        for (const auto& col : columns) {
            row.push_back(col->getValue(rowIdx));
        }
        auto result = expr_->evaluate(row, schema_);
        return result.toBool();
    }
    
    Vector<bool> filter(const Vector<SharedPtr<IColumn>>& columns) const override {
        Vector<bool> result;
        if (columns.empty()) return result;
        
        size_t rowCount = columns[0]->size();
        result.reserve(rowCount);
        
        for (size_t i = 0; i < rowCount; ++i) {
            result.push_back(match(i, columns));
        }
        return result;
    }

private:
    std::shared_ptr<IExpression> expr_;
    TableSchema schema_;
};

}

#endif
