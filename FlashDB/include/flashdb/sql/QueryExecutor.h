#ifndef FLASHDB_QUERY_EXECUTOR_H
#define FLASHDB_QUERY_EXECUTOR_H

#include "flashdb/core/Common.h"
#include "flashdb/core/Table.h"
#include "flashdb/core/StorageEngine.h"
#include "flashdb/sql/SQLParser.h"
#include "flashdb/sql/Expression.h"
#include <chrono>

namespace flashdb {

struct QueryResultColumn {
    String name;
    DataType type;
    
    QueryResultColumn() = default;
    QueryResultColumn(const String& n, DataType t) : name(n), type(t) {}
};

struct QueryResult {
    bool success;
    String errorMessage;
    Vector<QueryResultColumn> columns;
    Vector<Row> rows;
    size_t rowCount;
    size_t affectedRows;
    u64 executionTimeMs;
    String message;
    
    QueryResult() 
        : success(true), rowCount(0), affectedRows(0), executionTimeMs(0) {}
    
    static QueryResult Error(const String& msg) {
        QueryResult r;
        r.success = false;
        r.errorMessage = msg;
        return r;
    }
    
    static QueryResult OK(const String& msg = "") {
        QueryResult r;
        r.success = true;
        r.message = msg;
        return r;
    }
};

class Aggregator {
public:
    virtual ~Aggregator() = default;
    virtual void addRow(const Row& row, const TableSchema& schema) = 0;
    virtual Value getResult() = 0;
    virtual void reset() = 0;
};

class CountAggregator : public Aggregator {
public:
    CountAggregator(std::shared_ptr<IExpression> expr, bool distinct)
        : expr_(expr), distinct_(distinct), count_(0) {}
    
    void addRow(const Row& row, const TableSchema& schema) override {
        if (expr_) {
            Value val = expr_->evaluate(row, schema);
            if (!val.isNull()) {
                if (distinct_) {
                    String key = val.toString();
                    if (seen_.insert(key).second) {
                        ++count_;
                    }
                } else {
                    ++count_;
                }
            }
        } else {
            ++count_;
        }
    }
    
    Value getResult() override {
        return Value(static_cast<i64>(count_));
    }
    
    void reset() override {
        count_ = 0;
        seen_.clear();
    }

private:
    std::shared_ptr<IExpression> expr_;
    bool distinct_;
    size_t count_;
    std::unordered_set<String> seen_;
};

class SumAggregator : public Aggregator {
public:
    SumAggregator(std::shared_ptr<IExpression> expr)
        : expr_(expr), sum_(0.0), hasValue_(false) {}
    
    void addRow(const Row& row, const TableSchema& schema) override {
        Value val = expr_->evaluate(row, schema);
        if (!val.isNull()) {
            sum_ += val.toFloat64();
            hasValue_ = true;
        }
    }
    
    Value getResult() override {
        if (!hasValue_) return Value::Null();
        return Value(sum_);
    }
    
    void reset() override {
        sum_ = 0.0;
        hasValue_ = false;
    }

private:
    std::shared_ptr<IExpression> expr_;
    f64 sum_;
    bool hasValue_;
};

class AvgAggregator : public Aggregator {
public:
    AvgAggregator(std::shared_ptr<IExpression> expr)
        : expr_(expr), sum_(0.0), count_(0) {}
    
    void addRow(const Row& row, const TableSchema& schema) override {
        Value val = expr_->evaluate(row, schema);
        if (!val.isNull()) {
            sum_ += val.toFloat64();
            ++count_;
        }
    }
    
    Value getResult() override {
        if (count_ == 0) return Value::Null();
        return Value(sum_ / count_);
    }
    
    void reset() override {
        sum_ = 0.0;
        count_ = 0;
    }

private:
    std::shared_ptr<IExpression> expr_;
    f64 sum_;
    size_t count_;
};

class MinAggregator : public Aggregator {
public:
    MinAggregator(std::shared_ptr<IExpression> expr)
        : expr_(expr), hasValue_(false) {}
    
    void addRow(const Row& row, const TableSchema& schema) override {
        Value val = expr_->evaluate(row, schema);
        if (!val.isNull()) {
            if (!hasValue_ || ExpressionEvaluator::compareValues(val, min_) < 0) {
                min_ = val;
            }
            hasValue_ = true;
        }
    }
    
    Value getResult() override {
        if (!hasValue_) return Value::Null();
        return min_;
    }
    
    void reset() override {
        hasValue_ = false;
        min_ = Value::Null();
    }

private:
    std::shared_ptr<IExpression> expr_;
    bool hasValue_;
    Value min_;
};

class MaxAggregator : public Aggregator {
public:
    MaxAggregator(std::shared_ptr<IExpression> expr)
        : expr_(expr), hasValue_(false) {}
    
    void addRow(const Row& row, const TableSchema& schema) override {
        Value val = expr_->evaluate(row, schema);
        if (!val.isNull()) {
            if (!hasValue_ || ExpressionEvaluator::compareValues(val, max_) > 0) {
                max_ = val;
            }
            hasValue_ = true;
        }
    }
    
    Value getResult() override {
        if (!hasValue_) return Value::Null();
        return max_;
    }
    
    void reset() override {
        hasValue_ = false;
        max_ = Value::Null();
    }

private:
    std::shared_ptr<IExpression> expr_;
    bool hasValue_;
    Value max_;
};

class QueryExecutor {
public:
    QueryExecutor() : storage_(&StorageEngine::instance()) {}
    explicit QueryExecutor(StorageEngine* storage) : storage_(storage) {}
    
    QueryResult execute(const String& sql);
    QueryResult execute(const SQLStatement& stmt);
    
    QueryResult executeSelect(const SelectStatement& stmt);
    QueryResult executeInsert(const InsertStatement& stmt);
    QueryResult executeUpdate(const UpdateStatement& stmt);
    QueryResult executeDelete(const DeleteStatement& stmt);
    QueryResult executeCreateTable(const CreateTableStatement& stmt);
    QueryResult executeDropTable(const DropTableStatement& stmt);
    QueryResult executeCreateIndex(const CreateIndexStatement& stmt);
    QueryResult executeDropIndex(const DropIndexStatement& stmt);
    QueryResult executeCreateDatabase(const CreateDatabaseStatement& stmt);
    QueryResult executeUseDatabase(const UseDatabaseStatement& stmt);
    QueryResult executeShowDatabases();
    QueryResult executeShowTables();
    QueryResult executeShowColumns(const ShowColumnsStatement& stmt);
    QueryResult executeTruncate(const TruncateStatement& stmt);
    
    void setCurrentDatabase(const String& dbName) { currentDb_ = dbName; }
    const String& currentDatabase() const { return currentDb_; }

private:
    StorageEngine* storage_;
    String currentDb_;
    
    SharedPtr<Table> getTable(const String& tableName) const;
    
    Vector<size_t> filterRows(
        SharedPtr<Table> table,
        std::shared_ptr<IExpression> where,
        const TableSchema& schema);
    
    Vector<Row> projectRows(
        SharedPtr<Table> table,
        const Vector<size_t>& rowIndices,
        const Vector<SelectItem>& selectItems,
        const TableSchema& schema,
        Vector<QueryResultColumn>& outColumns);
    
    Vector<Row> sortRows(
        const Vector<Row>& rows,
        const Vector<OrderByItem>& orderBy,
        const TableSchema& schema);
    
    Vector<Row> aggregateRows(
        SharedPtr<Table> table,
        const Vector<size_t>& rowIndices,
        const Vector<SelectItem>& selectItems,
        const Vector<std::shared_ptr<IExpression>>& groupBy,
        std::shared_ptr<IExpression> having,
        const TableSchema& schema,
        Vector<QueryResultColumn>& outColumns);
    
    Row computeAggregateGroup(
        const Vector<Row>& groupRows,
        const Vector<SelectItem>& selectItems,
        const TableSchema& schema);
    
    UniquePtr<Aggregator> createAggregator(const AggregateExpression* aggExpr);
    
    Value evaluateExpression(
        std::shared_ptr<IExpression> expr,
        const Row& row,
        const TableSchema& schema);
};

}

#endif
