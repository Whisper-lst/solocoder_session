#ifndef FLASHDB_SQL_PARSER_H
#define FLASHDB_SQL_PARSER_H

#include "flashdb/core/Common.h"
#include "flashdb/sql/Expression.h"
#include <memory>
#include <vector>
#include <string>
#include <cctype>

namespace flashdb {

enum class StatementType {
    SELECT,
    INSERT,
    UPDATE,
    DELETE,
    CREATE_TABLE,
    DROP_TABLE,
    CREATE_INDEX,
    DROP_INDEX,
    CREATE_DATABASE,
    DROP_DATABASE,
    USE_DATABASE,
    SHOW_DATABASES,
    SHOW_TABLES,
    SHOW_COLUMNS,
    DESCRIBE,
    TRUNCATE,
    EXPLAIN,
    UNKNOWN
};

struct SelectItem {
    String name;
    std::shared_ptr<IExpression> expression;
    String alias;
    bool isStar;
    
    SelectItem() : isStar(false) {}
};

struct OrderByItem {
    std::shared_ptr<IExpression> expression;
    String columnName;
    bool ascending;
    
    OrderByItem() : ascending(true) {}
};

struct JoinClause {
    String tableName;
    String alias;
    String joinType;
    std::shared_ptr<IExpression> condition;
};

struct SelectStatement {
    Vector<SelectItem> selectItems;
    bool distinct;
    String fromTable;
    String fromAlias;
    Vector<JoinClause> joins;
    std::shared_ptr<IExpression> whereClause;
    Vector<std::shared_ptr<IExpression>> groupBy;
    std::shared_ptr<IExpression> havingClause;
    Vector<OrderByItem> orderBy;
    Optional<i64> limit;
    Optional<i64> offset;
};

struct InsertStatement {
    String tableName;
    Vector<String> columns;
    Vector<Vector<Value>> values;
    String selectSource;
    SelectStatement selectStmt;
};

struct UpdateStatement {
    String tableName;
    std::unordered_map<String, std::shared_ptr<IExpression>> assignments;
    std::shared_ptr<IExpression> whereClause;
};

struct DeleteStatement {
    String tableName;
    std::shared_ptr<IExpression> whereClause;
};

struct CreateTableStatement {
    String tableName;
    bool ifNotExists;
    Vector<ColumnSchema> columns;
    Vector<String> primaryKeys;
};

struct DropTableStatement {
    String tableName;
    bool ifExists;
};

struct CreateIndexStatement {
    String indexName;
    String tableName;
    Vector<String> columns;
    bool unique;
};

struct DropIndexStatement {
    String indexName;
    String tableName;
};

struct CreateDatabaseStatement {
    String dbName;
    bool ifNotExists;
};

struct UseDatabaseStatement {
    String dbName;
};

struct ShowColumnsStatement {
    String tableName;
};

struct TruncateStatement {
    String tableName;
};

struct SQLStatement {
    StatementType type;
    SelectStatement select;
    InsertStatement insert;
    UpdateStatement update;
    DeleteStatement delete_;
    CreateTableStatement createTable;
    DropTableStatement dropTable;
    CreateIndexStatement createIndex;
    DropIndexStatement dropIndex;
    CreateDatabaseStatement createDatabase;
    UseDatabaseStatement useDatabase;
    ShowColumnsStatement showColumns;
    TruncateStatement truncate;
    String originalSQL;
    
    SQLStatement() : type(StatementType::UNKNOWN) {}
};

class Token {
public:
    enum class Type {
        END,
        IDENTIFIER,
        STRING,
        NUMBER,
        KEYWORD,
        OPERATOR,
        PUNCTUATION,
        NULL_TOKEN,
        TRUE_TOKEN,
        FALSE_TOKEN
    };
    
    Token() : type_(Type::END) {}
    Token(Type t, const String& v) : type_(t), value_(v) {}
    
    Type type() const { return type_; }
    const String& value() const { return value_; }
    String toUpper() const {
        String upper;
        for (char c : value_) {
            upper += static_cast<char>(std::toupper(c));
        }
        return upper;
    }
    
    bool isKeyword(const String& keyword) const {
        return type_ == Type::KEYWORD && toUpper() == keyword;
    }
    
    bool isOperator(const String& op) const {
        return type_ == Type::OPERATOR && value_ == op;
    }

private:
    Type type_;
    String value_;
};

class Lexer {
public:
    explicit Lexer(const String& input) : input_(input), pos_(0), line_(1), column_(1) {}
    
    Token nextToken();
    Token peekToken();
    void skipWhitespace();
    
    u32 line() const { return line_; }
    u32 column() const { return column_; }
    const String& input() const { return input_; }

private:
    String input_;
    size_t pos_;
    u32 line_;
    u32 column_;
    Optional<Token> peeked_;
    
    char peekChar();
    char consumeChar();
    bool matchChar(char expected);
    
    Token scanIdentifierOrKeyword();
    Token scanString();
    Token scanNumber();
    Token scanOperator();
    
    bool isIdentifierStart(char c);
    bool isIdentifierPart(char c);
    
    static const std::unordered_map<String, Token::Type> keywords_;
};

class Parser {
public:
    explicit Parser(const String& sql) : lexer_(sql) {
        nextToken();
    }
    
    Status parse(SQLStatement& stmt);
    Status parseSelect(SelectStatement& stmt);
    Status parseInsert(InsertStatement& stmt);
    Status parseUpdate(UpdateStatement& stmt);
    Status parseDelete(DeleteStatement& stmt);
    Status parseCreateTable(CreateTableStatement& stmt);
    Status parseDropTable(DropTableStatement& stmt);
    Status parseCreateIndex(CreateIndexStatement& stmt);
    Status parseDropIndex(DropIndexStatement& stmt);
    Status parseCreateDatabase(CreateDatabaseStatement& stmt);
    Status parseUseDatabase(UseDatabaseStatement& stmt);
    Status parseShowColumns(ShowColumnsStatement& stmt);
    Status parseTruncate(TruncateStatement& stmt);
    
    std::shared_ptr<IExpression> parseExpression();
    std::shared_ptr<IExpression> parseOrExpression();
    std::shared_ptr<IExpression> parseAndExpression();
    std::shared_ptr<IExpression> parseNotExpression();
    std::shared_ptr<IExpression> parseComparison();
    std::shared_ptr<IExpression> parseAdditive();
    std::shared_ptr<IExpression> parseMultiplicative();
    std::shared_ptr<IExpression> parseUnary();
    std::shared_ptr<IExpression> parsePrimary();
    
    Vector<Value> parseValueList();
    Value parseValue();
    DataType parseDataType();

private:
    Lexer lexer_;
    Token currentToken_;
    Token prevToken_;
    
    void nextToken();
    bool match(const String& keyword);
    bool match(Token::Type type);
    Optional<String> consumeIdentifier();
    Optional<Value> consumeValue();
    Status expect(const String& keyword, const String& errorMsg);
    Status error(const String& message);
    
    bool isAggregateFunction(const String& name);
    AggregateFunc getAggregateFunc(const String& name);
};

class SQLParser {
public:
    static Status parse(const String& sql, SQLStatement& stmt);
    static Status parseAll(const String& sql, Vector<SQLStatement>& stmts);
};

}

#endif
