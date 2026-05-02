#include "flashdb/sql/QueryExecutor.h"
#include <algorithm>
#include <cmath>

namespace flashdb {

SharedPtr<Table> QueryExecutor::getTable(const String& tableName) const {
    if (currentDb_.empty()) {
        return storage_->getTable(tableName);
    }
    return storage_->getTable(currentDb_, tableName);
}

Vector<size_t> QueryExecutor::filterRows(
    SharedPtr<Table> table,
    std::shared_ptr<IExpression> where,
    const TableSchema& schema)
{
    Vector<size_t> result;
    if (!table) return result;
    
    size_t rowCount = table->rowCount();
    if (!where) {
        result.reserve(rowCount);
        for (size_t i = 0; i < rowCount; ++i) {
            result.push_back(i);
        }
        return result;
    }
    
    Vector<SharedPtr<IColumn>> columns;
    for (size_t i = 0; i < table->columnCount(); ++i) {
        columns.push_back(table->getColumn(i));
    }
    
    ExpressionFilter filter(where, schema);
    Vector<bool> mask = filter.filter(columns);
    
    result.reserve(mask.size());
    for (size_t i = 0; i < mask.size(); ++i) {
        if (mask[i]) {
            result.push_back(i);
        }
    }
    
    return result;
}

Vector<Row> QueryExecutor::projectRows(
    SharedPtr<Table> table,
    const Vector<size_t>& rowIndices,
    const Vector<SelectItem>& selectItems,
    const TableSchema& schema,
    Vector<QueryResultColumn>& outColumns)
{
    Vector<Row> result;
    if (!table) return result;
    
    outColumns.clear();
    bool allColumns = false;
    for (const auto& item : selectItems) {
        if (item.isStar) {
            allColumns = true;
            for (const auto& col : schema.columns) {
                outColumns.emplace_back(col.name, col.type);
            }
        } else {
            String colName = item.alias.empty() ? item.name : item.alias;
            outColumns.emplace_back(colName, DataType::INT64);
        }
    }
    
    if (allColumns) {
        result.reserve(rowIndices.size());
        for (size_t idx : rowIndices) {
            auto row = table->getRow(idx);
            if (row) {
                result.push_back(*row);
            }
        }
        return result;
    }
    
    result.reserve(rowIndices.size());
    for (size_t idx : rowIndices) {
        auto row = table->getRow(idx);
        if (!row) continue;
        
        Row projected;
        projected.reserve(selectItems.size());
        for (const auto& item : selectItems) {
            if (item.expression) {
                projected.push_back(item.expression->evaluate(*row, schema));
            }
        }
        result.push_back(projected);
    }
    
    return result;
}

Vector<Row> QueryExecutor::sortRows(
    const Vector<Row>& rows,
    const Vector<OrderByItem>& orderBy,
    const TableSchema& schema)
{
    if (orderBy.empty() || rows.empty()) {
        return rows;
    }
    
    Vector<size_t> indices;
    indices.reserve(rows.size());
    for (size_t i = 0; i < rows.size(); ++i) {
        indices.push_back(i);
    }
    
    std::sort(indices.begin(), indices.end(),
        [&](size_t a, size_t b) {
            for (const auto& item : orderBy) {
                Value va = item.expression ? 
                    item.expression->evaluate(rows[a], schema) : Value::Null();
                Value vb = item.expression ? 
                    item.expression->evaluate(rows[b], schema) : Value::Null();
                
                i32 cmp = ExpressionEvaluator::compareValues(va, vb);
                if (cmp != 0) {
                    return item.ascending ? (cmp < 0) : (cmp > 0);
                }
            }
            return a < b;
        });
    
    Vector<Row> result;
    result.reserve(rows.size());
    for (size_t idx : indices) {
        result.push_back(rows[idx]);
    }
    
    return result;
}

UniquePtr<Aggregator> QueryExecutor::createAggregator(const AggregateExpression* aggExpr) {
    if (!aggExpr) return nullptr;
    
    switch (aggExpr->aggregateFunc()) {
        case AggregateFunc::COUNT:
            return std::make_unique<CountAggregator>(aggExpr->operand(), aggExpr->isDistinct());
        case AggregateFunc::SUM:
            return std::make_unique<SumAggregator>(aggExpr->operand());
        case AggregateFunc::AVG:
            return std::make_unique<AvgAggregator>(aggExpr->operand());
        case AggregateFunc::MIN:
            return std::make_unique<MinAggregator>(aggExpr->operand());
        case AggregateFunc::MAX:
            return std::make_unique<MaxAggregator>(aggExpr->operand());
        default:
            return nullptr;
    }
}

Row QueryExecutor::computeAggregateGroup(
    const Vector<Row>& groupRows,
    const Vector<SelectItem>& selectItems,
    const TableSchema& schema)
{
    Row result;
    result.reserve(selectItems.size());
    
    for (const auto& item : selectItems) {
        if (!item.expression) {
            result.push_back(Value::Null());
            continue;
        }
        
        if (item.expression->type() == ExpressionType::AGGREGATE) {
            auto aggExpr = std::dynamic_pointer_cast<AggregateExpression>(item.expression);
            auto aggregator = createAggregator(aggExpr.get());
            if (aggregator) {
                for (const auto& row : groupRows) {
                    aggregator->addRow(row, schema);
                }
                result.push_back(aggregator->getResult());
            } else {
                result.push_back(Value::Null());
            }
        } else {
            if (!groupRows.empty()) {
                result.push_back(item.expression->evaluate(groupRows[0], schema));
            } else {
                result.push_back(Value::Null());
            }
        }
    }
    
    return result;
}

Vector<Row> QueryExecutor::aggregateRows(
    SharedPtr<Table> table,
    const Vector<size_t>& rowIndices,
    const Vector<SelectItem>& selectItems,
    const Vector<std::shared_ptr<IExpression>>& groupBy,
    std::shared_ptr<IExpression> having,
    const TableSchema& schema,
    Vector<QueryResultColumn>& outColumns)
{
    Vector<Row> result;
    
    outColumns.clear();
    for (const auto& item : selectItems) {
        String colName = item.alias.empty() ? item.name : item.alias;
        outColumns.emplace_back(colName, DataType::INT64);
    }
    
    Vector<Row> allRows;
    allRows.reserve(rowIndices.size());
    for (size_t idx : rowIndices) {
        auto row = table->getRow(idx);
        if (row) {
            allRows.push_back(*row);
        }
    }
    
    if (groupBy.empty()) {
        Row aggregated = computeAggregateGroup(allRows, selectItems, schema);
        
        if (having) {
            if (!having->evaluate(aggregated, schema).toBool()) {
                return result;
            }
        }
        
        result.push_back(aggregated);
        return result;
    }
    
    std::unordered_map<String, Vector<Row>> groups;
    for (const auto& row : allRows) {
        String key;
        for (const auto& expr : groupBy) {
            Value v = expr->evaluate(row, schema);
            key += v.toString() + "\0";
        }
        groups[key].push_back(row);
    }
    
    for (const auto& [key, groupRows] : groups) {
        Row aggregated = computeAggregateGroup(groupRows, selectItems, schema);
        
        if (having) {
            if (!having->evaluate(aggregated, schema).toBool()) {
                continue;
            }
        }
        
        result.push_back(aggregated);
    }
    
    return result;
}

QueryResult QueryExecutor::execute(const String& sql) {
    Timer timer;
    
    SQLStatement stmt;
    Status parseStatus = SQLParser::parse(sql, stmt);
    if (!parseStatus.ok()) {
        QueryResult result;
        result.success = false;
        result.errorMessage = parseStatus.message();
        result.executionTimeMs = static_cast<u64>(timer.elapsedMilliseconds());
        return result;
    }
    
    return execute(stmt);
}

QueryResult QueryExecutor::execute(const SQLStatement& stmt) {
    Timer timer;
    QueryResult result;
    
    storage_->incrementQueryCount();
    
    switch (stmt.type) {
        case StatementType::SELECT:
            result = executeSelect(stmt.select);
            break;
        case StatementType::INSERT:
            result = executeInsert(stmt.insert);
            break;
        case StatementType::UPDATE:
            result = executeUpdate(stmt.update);
            break;
        case StatementType::DELETE:
            result = executeDelete(stmt.delete_);
            break;
        case StatementType::CREATE_TABLE:
            result = executeCreateTable(stmt.createTable);
            break;
        case StatementType::DROP_TABLE:
            result = executeDropTable(stmt.dropTable);
            break;
        case StatementType::CREATE_INDEX:
            result = executeCreateIndex(stmt.createIndex);
            break;
        case StatementType::DROP_INDEX:
            result = executeDropIndex(stmt.dropIndex);
            break;
        case StatementType::CREATE_DATABASE:
            result = executeCreateDatabase(stmt.createDatabase);
            break;
        case StatementType::USE_DATABASE:
            result = executeUseDatabase(stmt.useDatabase);
            break;
        case StatementType::SHOW_DATABASES:
            result = executeShowDatabases();
            break;
        case StatementType::SHOW_TABLES:
            result = executeShowTables();
            break;
        case StatementType::SHOW_COLUMNS:
            result = executeShowColumns(stmt.showColumns);
            break;
        case StatementType::TRUNCATE:
            result = executeTruncate(stmt.truncate);
            break;
        default:
            result.success = false;
            result.errorMessage = "Unknown statement type";
    }
    
    result.executionTimeMs = static_cast<u64>(timer.elapsedMilliseconds());
    return result;
}

QueryResult QueryExecutor::executeSelect(const SelectStatement& stmt) {
    QueryResult result;
    
    if (stmt.fromTable.empty()) {
        result.columns.emplace_back("result", DataType::INT64);
        result.rows.emplace_back();
        result.rows[0].push_back(Value(static_cast<i64>(1)));
        result.rowCount = 1;
        return result;
    }
    
    auto table = getTable(stmt.fromTable);
    if (!table) {
        return QueryResult::Error("Table '" + stmt.fromTable + "' not found");
    }
    
    const auto& schema = table->schema();
    Vector<size_t> filteredIndices = filterRows(table, stmt.whereClause, schema);
    
    bool hasAggregate = false;
    for (const auto& item : stmt.selectItems) {
        if (item.expression && item.expression->type() == ExpressionType::AGGREGATE) {
            hasAggregate = true;
            break;
        }
    }
    
    if (hasAggregate || !stmt.groupBy.empty()) {
        result.rows = aggregateRows(
            table, filteredIndices, stmt.selectItems, 
            stmt.groupBy, stmt.havingClause, schema, result.columns);
    } else {
        result.rows = projectRows(
            table, filteredIndices, stmt.selectItems, schema, result.columns);
    }
    
    if (!stmt.orderBy.empty()) {
        result.rows = sortRows(result.rows, stmt.orderBy, schema);
    }
    
    if (stmt.offset) {
        i64 offset = *stmt.offset;
        if (offset > 0 && static_cast<size_t>(offset) < result.rows.size()) {
            result.rows.erase(result.rows.begin(), result.rows.begin() + static_cast<size_t>(offset));
        } else if (offset > 0) {
            result.rows.clear();
        }
    }
    
    if (stmt.limit) {
        i64 limit = *stmt.limit;
        if (limit >= 0 && static_cast<size_t>(limit) < result.rows.size()) {
            result.rows.resize(static_cast<size_t>(limit));
        }
    }
    
    result.rowCount = result.rows.size();
    return result;
}

QueryResult QueryExecutor::executeInsert(const InsertStatement& stmt) {
    QueryResult result;
    
    auto table = getTable(stmt.tableName);
    if (!table) {
        return QueryResult::Error("Table '" + stmt.tableName + "' not found");
    }
    
    const auto& schema = table->schema();
    
    for (const auto& values : stmt.values) {
        Row row;
        if (stmt.columns.empty()) {
            row = values;
        } else {
            row.resize(schema.columns.size(), Value::Null());
            for (size_t i = 0; i < stmt.columns.size() && i < values.size(); ++i) {
                i32 colIdx = schema.getColumnIndex(stmt.columns[i]);
                if (colIdx >= 0) {
                    row[static_cast<size_t>(colIdx)] = values[i];
                }
            }
        }
        
        Status status = table->insertRow(row);
        if (!status.ok()) {
            return QueryResult::Error(status.message());
        }
        result.affectedRows++;
    }
    
    result.message = "Inserted " + std::to_string(result.affectedRows) + " rows";
    return result;
}

QueryResult QueryExecutor::executeUpdate(const UpdateStatement&) {
    return QueryResult::Error("UPDATE not implemented yet");
}

QueryResult QueryExecutor::executeDelete(const DeleteStatement&) {
    return QueryResult::Error("DELETE not implemented yet");
}

QueryResult QueryExecutor::executeCreateTable(const CreateTableStatement& stmt) {
    TableSchema schema;
    schema.name = stmt.tableName;
    schema.columns = stmt.columns;
    schema.primaryKeys = stmt.primaryKeys;
    
    Status status;
    if (currentDb_.empty()) {
        status = storage_->createTable(schema);
    } else {
        status = storage_->createTable(currentDb_, schema);
    }
    
    if (!status.ok()) {
        if (stmt.ifNotExists && status.code() == Status::ALREADY_EXISTS) {
            return QueryResult::OK("Table already exists (IF NOT EXISTS)");
        }
        return QueryResult::Error(status.message());
    }
    
    return QueryResult::OK("Table '" + stmt.tableName + "' created");
}

QueryResult QueryExecutor::executeDropTable(const DropTableStatement& stmt) {
    Status status;
    if (currentDb_.empty()) {
        status = storage_->dropTable(stmt.tableName);
    } else {
        status = storage_->dropTable(currentDb_, stmt.tableName);
    }
    
    if (!status.ok()) {
        if (stmt.ifExists && status.code() == Status::NOT_FOUND) {
            return QueryResult::OK("Table not found (IF EXISTS)");
        }
        return QueryResult::Error(status.message());
    }
    
    return QueryResult::OK("Table '" + stmt.tableName + "' dropped");
}

QueryResult QueryExecutor::executeCreateIndex(const CreateIndexStatement& stmt) {
    Status status;
    if (currentDb_.empty()) {
        status = storage_->addIndex(stmt.tableName, stmt.indexName, stmt.columns);
    } else {
        status = storage_->addIndex(currentDb_, stmt.tableName, stmt.indexName, stmt.columns);
    }
    
    if (!status.ok()) {
        return QueryResult::Error(status.message());
    }
    
    return QueryResult::OK("Index '" + stmt.indexName + "' created");
}

QueryResult QueryExecutor::executeDropIndex(const DropIndexStatement& stmt) {
    if (currentDb_.empty()) {
        storage_->removeIndex(stmt.tableName, stmt.indexName);
    } else {
        storage_->removeIndex(currentDb_, stmt.tableName, stmt.indexName);
    }
    
    return QueryResult::OK("Index '" + stmt.indexName + "' dropped");
}

QueryResult QueryExecutor::executeCreateDatabase(const CreateDatabaseStatement& stmt) {
    Status status = storage_->createDatabase(stmt.dbName);
    if (!status.ok()) {
        if (stmt.ifNotExists && status.code() == Status::ALREADY_EXISTS) {
            return QueryResult::OK("Database already exists (IF NOT EXISTS)");
        }
        return QueryResult::Error(status.message());
    }
    
    return QueryResult::OK("Database '" + stmt.dbName + "' created");
}

QueryResult QueryExecutor::executeUseDatabase(const UseDatabaseStatement& stmt) {
    if (storage_->selectDatabase(stmt.dbName)) {
        currentDb_ = stmt.dbName;
        return QueryResult::OK("Database changed to '" + stmt.dbName + "'");
    }
    return QueryResult::Error("Database '" + stmt.dbName + "' not found");
}

QueryResult QueryExecutor::executeShowDatabases() {
    QueryResult result;
    result.columns.emplace_back("Database", DataType::STRING);
    
    auto dbs = storage_->listDatabases();
    for (const auto& db : dbs) {
        result.rows.emplace_back();
        result.rows.back().push_back(Value(db));
    }
    result.rowCount = result.rows.size();
    return result;
}

QueryResult QueryExecutor::executeShowTables() {
    QueryResult result;
    
    String dbName = currentDb_.empty() ? "default" : currentDb_;
    auto tables = storage_->listTables(dbName);
    
    result.columns.emplace_back("Tables_in_" + dbName, DataType::STRING);
    for (const auto& table : tables) {
        result.rows.emplace_back();
        result.rows.back().push_back(Value(table));
    }
    result.rowCount = result.rows.size();
    return result;
}

QueryResult QueryExecutor::executeShowColumns(const ShowColumnsStatement& stmt) {
    QueryResult result;
    
    auto table = getTable(stmt.tableName);
    if (!table) {
        return QueryResult::Error("Table '" + stmt.tableName + "' not found");
    }
    
    const auto& schema = table->schema();
    
    result.columns.emplace_back("Field", DataType::STRING);
    result.columns.emplace_back("Type", DataType::STRING);
    result.columns.emplace_back("Null", DataType::STRING);
    result.columns.emplace_back("Key", DataType::STRING);
    result.columns.emplace_back("Default", DataType::STRING);
    result.columns.emplace_back("Comment", DataType::STRING);
    
    for (const auto& col : schema.columns) {
        String typeStr;
        switch (col.type) {
            case DataType::INT8: typeStr = "TINYINT"; break;
            case DataType::INT16: typeStr = "SMALLINT"; break;
            case DataType::INT32: typeStr = "INT"; break;
            case DataType::INT64: typeStr = "BIGINT"; break;
            case DataType::FLOAT32: typeStr = "FLOAT"; break;
            case DataType::FLOAT64: typeStr = "DOUBLE"; break;
            case DataType::BOOLEAN: typeStr = "BOOLEAN"; break;
            case DataType::STRING: typeStr = "VARCHAR"; break;
            case DataType::DATE: typeStr = "DATE"; break;
            case DataType::DATETIME: typeStr = "DATETIME"; break;
            case DataType::BINARY: typeStr = "BINARY"; break;
            default: typeStr = "UNKNOWN";
        }
        
        result.rows.emplace_back();
        result.rows.back().push_back(Value(col.name));
        result.rows.back().push_back(Value(typeStr));
        result.rows.back().push_back(Value(col.nullable ? "YES" : "NO"));
        result.rows.back().push_back(Value(col.isPrimaryKey ? "PRI" : ""));
        result.rows.back().push_back(Value(col.defaultValue));
        result.rows.back().push_back(Value(col.comment));
    }
    
    result.rowCount = result.rows.size();
    return result;
}

QueryResult QueryExecutor::executeTruncate(const TruncateStatement& stmt) {
    if (currentDb_.empty()) {
        storage_->truncateTable(stmt.tableName);
    } else {
        storage_->truncateTable(currentDb_, stmt.tableName);
    }
    
    return QueryResult::OK("Table '" + stmt.tableName + "' truncated");
}

}
