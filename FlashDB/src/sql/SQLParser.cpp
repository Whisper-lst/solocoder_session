#include "flashdb/sql/SQLParser.h"
#include <sstream>
#include <cctype>
#include <stdexcept>

namespace flashdb {

const std::unordered_map<String, Token::Type> Lexer::keywords_ = {
    {"SELECT", Token::Type::KEYWORD},
    {"FROM", Token::Type::KEYWORD},
    {"WHERE", Token::Type::KEYWORD},
    {"AND", Token::Type::KEYWORD},
    {"OR", Token::Type::KEYWORD},
    {"NOT", Token::Type::KEYWORD},
    {"IN", Token::Type::KEYWORD},
    {"LIKE", Token::Type::KEYWORD},
    {"IS", Token::Type::KEYWORD},
    {"NULL", Token::Type::NULL_TOKEN},
    {"TRUE", Token::Type::TRUE_TOKEN},
    {"FALSE", Token::Type::FALSE_TOKEN},
    {"AS", Token::Type::KEYWORD},
    {"DISTINCT", Token::Type::KEYWORD},
    {"ALL", Token::Type::KEYWORD},
    {"GROUP", Token::Type::KEYWORD},
    {"BY", Token::Type::KEYWORD},
    {"HAVING", Token::Type::KEYWORD},
    {"ORDER", Token::Type::KEYWORD},
    {"LIMIT", Token::Type::KEYWORD},
    {"OFFSET", Token::Type::KEYWORD},
    {"ASC", Token::Type::KEYWORD},
    {"DESC", Token::Type::KEYWORD},
    {"INSERT", Token::Type::KEYWORD},
    {"INTO", Token::Type::KEYWORD},
    {"VALUES", Token::Type::KEYWORD},
    {"UPDATE", Token::Type::KEYWORD},
    {"SET", Token::Type::KEYWORD},
    {"DELETE", Token::Type::KEYWORD},
    {"CREATE", Token::Type::KEYWORD},
    {"TABLE", Token::Type::KEYWORD},
    {"INDEX", Token::Type::KEYWORD},
    {"UNIQUE", Token::Type::KEYWORD},
    {"ON", Token::Type::KEYWORD},
    {"DROP", Token::Type::KEYWORD},
    {"DATABASE", Token::Type::KEYWORD},
    {"SCHEMA", Token::Type::KEYWORD},
    {"IF", Token::Type::KEYWORD},
    {"EXISTS", Token::Type::KEYWORD},
    {"NOT", Token::Type::KEYWORD},
    {"USE", Token::Type::KEYWORD},
    {"SHOW", Token::Type::KEYWORD},
    {"DATABASES", Token::Type::KEYWORD},
    {"TABLES", Token::Type::KEYWORD},
    {"COLUMNS", Token::Type::KEYWORD},
    {"DESCRIBE", Token::Type::KEYWORD},
    {"DESC", Token::Type::KEYWORD},
    {"TRUNCATE", Token::Type::KEYWORD},
    {"EXPLAIN", Token::Type::KEYWORD},
    {"PRIMARY", Token::Type::KEYWORD},
    {"KEY", Token::Type::KEYWORD},
    {"DEFAULT", Token::Type::KEYWORD},
    {"COMMENT", Token::Type::KEYWORD},
    {"INT", Token::Type::KEYWORD},
    {"INTEGER", Token::Type::KEYWORD},
    {"BIGINT", Token::Type::KEYWORD},
    {"SMALLINT", Token::Type::KEYWORD},
    {"TINYINT", Token::Type::KEYWORD},
    {"FLOAT", Token::Type::KEYWORD},
    {"DOUBLE", Token::Type::KEYWORD},
    {"REAL", Token::Type::KEYWORD},
    {"BOOLEAN", Token::Type::KEYWORD},
    {"BOOL", Token::Type::KEYWORD},
    {"VARCHAR", Token::Type::KEYWORD},
    {"CHAR", Token::Type::KEYWORD},
    {"TEXT", Token::Type::KEYWORD},
    {"STRING", Token::Type::KEYWORD},
    {"DATE", Token::Type::KEYWORD},
    {"DATETIME", Token::Type::KEYWORD},
    {"TIMESTAMP", Token::Type::KEYWORD},
    {"TIME", Token::Type::KEYWORD},
    {"BINARY", Token::Type::KEYWORD},
    {"BLOB", Token::Type::KEYWORD},
    {"AUTO_INCREMENT", Token::Type::KEYWORD},
    {"UNSIGNED", Token::Type::KEYWORD},
    {"NOT", Token::Type::KEYWORD},
    {"NULL", Token::Type::NULL_TOKEN},
    {"COUNT", Token::Type::KEYWORD},
    {"SUM", Token::Type::KEYWORD},
    {"AVG", Token::Type::KEYWORD},
    {"MIN", Token::Type::KEYWORD},
    {"MAX", Token::Type::KEYWORD},
    {"FIRST", Token::Type::KEYWORD},
    {"LAST", Token::Type::KEYWORD},
    {"CAST", Token::Type::KEYWORD},
    {"CONVERT", Token::Type::KEYWORD},
    {"CASE", Token::Type::KEYWORD},
    {"WHEN", Token::Type::KEYWORD},
    {"THEN", Token::Type::KEYWORD},
    {"ELSE", Token::Type::KEYWORD},
    {"END", Token::Type::KEYWORD},
    {"JOIN", Token::Type::KEYWORD},
    {"LEFT", Token::Type::KEYWORD},
    {"RIGHT", Token::Type::KEYWORD},
    {"FULL", Token::Type::KEYWORD},
    {"INNER", Token::Type::KEYWORD},
    {"OUTER", Token::Type::KEYWORD},
    {"CROSS", Token::Type::KEYWORD},
    {"USING", Token::Type::KEYWORD},
    {"NATURAL", Token::Type::KEYWORD},
    {"UNION", Token::Type::KEYWORD},
    {"INTERSECT", Token::Type::KEYWORD},
    {"EXCEPT", Token::Type::KEYWORD},
};

char Lexer::peekChar() {
    if (pos_ >= input_.size()) return '\0';
    return input_[pos_];
}

char Lexer::consumeChar() {
    if (pos_ >= input_.size()) return '\0';
    char c = input_[pos_++];
    if (c == '\n') {
        line_++;
        column_ = 1;
    } else {
        column_++;
    }
    return c;
}

bool Lexer::matchChar(char expected) {
    if (peekChar() == expected) {
        consumeChar();
        return true;
    }
    return false;
}

void Lexer::skipWhitespace() {
    while (true) {
        char c = peekChar();
        if (std::isspace(static_cast<unsigned char>(c))) {
            consumeChar();
        } else if (c == '-') {
            if (pos_ + 1 < input_.size() && input_[pos_ + 1] == '-') {
                while (peekChar() != '\0' && peekChar() != '\n') {
                    consumeChar();
                }
            } else {
                break;
            }
        } else if (c == '/') {
            if (pos_ + 1 < input_.size() && input_[pos_ + 1] == '*') {
                consumeChar();
                consumeChar();
                while (peekChar() != '\0') {
                    if (peekChar() == '*' && pos_ + 1 < input_.size() && input_[pos_ + 1] == '/') {
                        consumeChar();
                        consumeChar();
                        break;
                    }
                    consumeChar();
                }
            } else {
                break;
            }
        } else {
            break;
        }
    }
}

bool Lexer::isIdentifierStart(char c) {
    return std::isalpha(static_cast<unsigned char>(c)) || c == '_';
}

bool Lexer::isIdentifierPart(char c) {
    return std::isalnum(static_cast<unsigned char>(c)) || c == '_';
}

Token Lexer::scanIdentifierOrKeyword() {
    size_t start = pos_;
    while (isIdentifierPart(peekChar())) {
        consumeChar();
    }
    String value = input_.substr(start, pos_ - start);
    String upper;
    for (char c : value) upper += static_cast<char>(std::toupper(c));
    
    auto it = keywords_.find(upper);
    if (it != keywords_.end()) {
        if (upper == "NULL") return Token(Token::Type::NULL_TOKEN, value);
        if (upper == "TRUE") return Token(Token::Type::TRUE_TOKEN, value);
        if (upper == "FALSE") return Token(Token::Type::FALSE_TOKEN, value);
        return Token(Token::Type::KEYWORD, value);
    }
    return Token(Token::Type::IDENTIFIER, value);
}

Token Lexer::scanString() {
    char quote = consumeChar();
    size_t start = pos_;
    String value;
    
    while (peekChar() != '\0' && peekChar() != quote) {
        if (peekChar() == '\\') {
            consumeChar();
            char c = consumeChar();
            switch (c) {
                case 'n': value += '\n'; break;
                case 't': value += '\t'; break;
                case 'r': value += '\r'; break;
                case 'b': value += '\b'; break;
                case 'f': value += '\f'; break;
                case '\\': value += '\\'; break;
                case '\'': value += '\''; break;
                case '"': value += '"'; break;
                default: value += c;
            }
        } else {
            value += consumeChar();
        }
    }
    
    if (peekChar() == quote) {
        consumeChar();
    }
    
    return Token(Token::Type::STRING, value);
}

Token Lexer::scanNumber() {
    size_t start = pos_;
    bool hasDot = false;
    bool hasExp = false;
    
    while (std::isdigit(static_cast<unsigned char>(peekChar()))) {
        consumeChar();
    }
    
    if (peekChar() == '.') {
        hasDot = true;
        consumeChar();
        while (std::isdigit(static_cast<unsigned char>(peekChar()))) {
            consumeChar();
        }
    }
    
    if (peekChar() == 'e' || peekChar() == 'E') {
        hasExp = true;
        consumeChar();
        if (peekChar() == '+' || peekChar() == '-') {
            consumeChar();
        }
        while (std::isdigit(static_cast<unsigned char>(peekChar()))) {
            consumeChar();
        }
    }
    
    String value = input_.substr(start, pos_ - start);
    return Token(Token::Type::NUMBER, value);
}

Token Lexer::scanOperator() {
    char c = peekChar();
    
    if (c == '=' || c == '!' || c == '<' || c == '>') {
        String op;
        op += consumeChar();
        if (peekChar() == '=') {
            op += consumeChar();
        }
        return Token(Token::Type::OPERATOR, op);
    }
    
    if (c == '|') {
        consumeChar();
        if (peekChar() == '|') {
            consumeChar();
            return Token(Token::Type::OPERATOR, "||");
        }
        return Token(Token::Type::OPERATOR, "|");
    }
    
    if (c == '&') {
        consumeChar();
        if (peekChar() == '&') {
            consumeChar();
            return Token(Token::Type::OPERATOR, "&&");
        }
        return Token(Token::Type::OPERATOR, "&");
    }
    
    return Token(Token::Type::OPERATOR, String(1, consumeChar()));
}

Token Lexer::nextToken() {
    if (peeked_) {
        Token t = *peeked_;
        peeked_.reset();
        return t;
    }
    
    skipWhitespace();
    
    char c = peekChar();
    if (c == '\0') {
        return Token(Token::Type::END, "");
    }
    
    if (isIdentifierStart(c)) {
        return scanIdentifierOrKeyword();
    }
    
    if (c == '\'' || c == '"') {
        return scanString();
    }
    
    if (std::isdigit(static_cast<unsigned char>(c)) || 
        (c == '.' && pos_ + 1 < input_.size() && std::isdigit(static_cast<unsigned char>(input_[pos_ + 1])))) {
        return scanNumber();
    }
    
    if (c == '(' || c == ')' || c == ',' || c == ';' || c == '.' || 
        c == '+' || c == '-' || c == '*' || c == '/' || c == '%') {
        return Token(Token::Type::PUNCTUATION, String(1, consumeChar()));
    }
    
    return scanOperator();
}

Token Lexer::peekToken() {
    if (!peeked_) {
        peeked_ = nextToken();
    }
    return *peeked_;
}

void Parser::nextToken() {
    prevToken_ = currentToken_;
    currentToken_ = lexer_.nextToken();
}

bool Parser::match(const String& keyword) {
    if (currentToken_.isKeyword(keyword)) {
        nextToken();
        return true;
    }
    return false;
}

bool Parser::match(Token::Type type) {
    if (currentToken_.type() == type) {
        nextToken();
        return true;
    }
    return false;
}

Optional<String> Parser::consumeIdentifier() {
    if (currentToken_.type() == Token::Type::IDENTIFIER) {
        String val = currentToken_.value();
        nextToken();
        return val;
    }
    return std::nullopt;
}

Optional<Value> Parser::consumeValue() {
    if (currentToken_.type() == Token::Type::NULL_TOKEN) {
        nextToken();
        return Value::Null();
    }
    if (currentToken_.type() == Token::Type::TRUE_TOKEN) {
        nextToken();
        return Value(true);
    }
    if (currentToken_.type() == Token::Type::FALSE_TOKEN) {
        nextToken();
        return Value(false);
    }
    if (currentToken_.type() == Token::Type::STRING) {
        String val = currentToken_.value();
        nextToken();
        return Value(val);
    }
    if (currentToken_.type() == Token::Type::NUMBER) {
        String val = currentToken_.value();
        nextToken();
        if (val.find('.') != String::npos || val.find('e') != String::npos || 
            val.find('E') != String::npos) {
            try {
                return Value(std::stod(val));
            } catch (...) {
                return Value(static_cast<f64>(0.0));
            }
        } else {
            try {
                return Value(static_cast<i64>(std::stoll(val)));
            } catch (...) {
                try {
                    return Value(static_cast<u64>(std::stoull(val)));
                } catch (...) {
                    return Value(static_cast<i64>(0));
                }
            }
        }
    }
    return std::nullopt;
}

Status Parser::expect(const String& keyword, const String& errorMsg) {
    if (!match(keyword)) {
        return error(errorMsg);
    }
    return Status::OK();
}

Status Parser::error(const String& message) {
    std::ostringstream oss;
    oss << "Parse error at line " << lexer_.line() << ", column " << lexer_.column() 
        << ": " << message;
    return Status::ParseError(oss.str());
}

bool Parser::isAggregateFunction(const String& name) {
    String upper = name;
    for (char& c : upper) c = static_cast<char>(std::toupper(c));
    return upper == "COUNT" || upper == "SUM" || upper == "AVG" || 
           upper == "MIN" || upper == "MAX" || upper == "FIRST" || upper == "LAST";
}

AggregateFunc Parser::getAggregateFunc(const String& name) {
    String upper = name;
    for (char& c : upper) c = static_cast<char>(std::toupper(c));
    if (upper == "COUNT") return AggregateFunc::COUNT;
    if (upper == "SUM") return AggregateFunc::SUM;
    if (upper == "AVG") return AggregateFunc::AVG;
    if (upper == "MIN") return AggregateFunc::MIN;
    if (upper == "MAX") return AggregateFunc::MAX;
    if (upper == "FIRST") return AggregateFunc::FIRST;
    if (upper == "LAST") return AggregateFunc::LAST;
    return AggregateFunc::COUNT;
}

std::shared_ptr<IExpression> Parser::parseExpression() {
    return parseOrExpression();
}

std::shared_ptr<IExpression> Parser::parseOrExpression() {
    auto left = parseAndExpression();
    while (match("OR")) {
        auto right = parseAndExpression();
        left = std::make_shared<BinaryExpression>(BinaryOp::OR, left, right);
    }
    return left;
}

std::shared_ptr<IExpression> Parser::parseAndExpression() {
    auto left = parseNotExpression();
    while (match("AND")) {
        auto right = parseNotExpression();
        left = std::make_shared<BinaryExpression>(BinaryOp::AND, left, right);
    }
    return left;
}

std::shared_ptr<IExpression> Parser::parseNotExpression() {
    if (match("NOT")) {
        auto operand = parseNotExpression();
        return std::make_shared<UnaryExpression>(UnaryOp::NOT, operand);
    }
    return parseComparison();
}

std::shared_ptr<IExpression> Parser::parseComparison() {
    auto left = parseAdditive();
    
    while (true) {
        if (match("IS")) {
            bool notNull = match("NOT");
            if (match("NULL")) {
                if (notNull) {
                    return std::make_shared<UnaryExpression>(UnaryOp::IS_NOT_NULL, left);
                }
                return std::make_shared<UnaryExpression>(UnaryOp::IS_NULL, left);
            }
        }
        
        BinaryOp op;
        if (currentToken_.isOperator("=") || currentToken_.isOperator("==")) {
            op = BinaryOp::EQ;
            nextToken();
        } else if (currentToken_.isOperator("!=") || currentToken_.isOperator("<>")) {
            op = BinaryOp::NE;
            nextToken();
        } else if (currentToken_.isOperator("<")) {
            op = BinaryOp::LT;
            nextToken();
        } else if (currentToken_.isOperator("<=")) {
            op = BinaryOp::LE;
            nextToken();
        } else if (currentToken_.isOperator(">")) {
            op = BinaryOp::GT;
            nextToken();
        } else if (currentToken_.isOperator(">=")) {
            op = BinaryOp::GE;
            nextToken();
        } else if (match("LIKE")) {
            op = BinaryOp::LIKE;
        } else if (match("IN")) {
            if (match("(")) {
                Vector<Value> values;
                while (!match(")")) {
                    auto val = parseValue();
                    values.push_back(val);
                    if (!match(",")) break;
                }
                
                if (values.size() == 1) {
                    auto right = std::make_shared<LiteralExpression>(values[0]);
                    left = std::make_shared<BinaryExpression>(BinaryOp::EQ, left, right);
                }
                return left;
            }
            continue;
        } else {
            break;
        }
        
        auto right = parseAdditive();
        left = std::make_shared<BinaryExpression>(op, left, right);
    }
    
    return left;
}

std::shared_ptr<IExpression> Parser::parseAdditive() {
    auto left = parseMultiplicative();
    
    while (true) {
        BinaryOp op;
        if (currentToken_.isOperator("+")) {
            op = BinaryOp::ADD;
            nextToken();
        } else if (currentToken_.isOperator("-")) {
            op = BinaryOp::SUB;
            nextToken();
        } else {
            break;
        }
        
        auto right = parseMultiplicative();
        left = std::make_shared<BinaryExpression>(op, left, right);
    }
    
    return left;
}

std::shared_ptr<IExpression> Parser::parseMultiplicative() {
    auto left = parseUnary();
    
    while (true) {
        BinaryOp op;
        if (currentToken_.isOperator("*")) {
            op = BinaryOp::MUL;
            nextToken();
        } else if (currentToken_.isOperator("/")) {
            op = BinaryOp::DIV;
            nextToken();
        } else if (currentToken_.isOperator("%")) {
            op = BinaryOp::MOD;
            nextToken();
        } else {
            break;
        }
        
        auto right = parseUnary();
        left = std::make_shared<BinaryExpression>(op, left, right);
    }
    
    return left;
}

std::shared_ptr<IExpression> Parser::parseUnary() {
    if (currentToken_.isOperator("-")) {
        nextToken();
        auto operand = parsePrimary();
        return std::make_shared<UnaryExpression>(UnaryOp::NEGATE, operand);
    }
    if (currentToken_.isOperator("+")) {
        nextToken();
        return parsePrimary();
    }
    return parsePrimary();
}

std::shared_ptr<IExpression> Parser::parsePrimary() {
    if (match("(")) {
        auto expr = parseExpression();
        if (!match(")")) {
            return nullptr;
        }
        return expr;
    }
    
    if (currentToken_.type() == Token::Type::IDENTIFIER) {
        String ident = currentToken_.value();
        nextToken();
        
        if (match("(")) {
            if (isAggregateFunction(ident)) {
                AggregateFunc func = getAggregateFunc(ident);
                bool distinct = match("DISTINCT");
                std::shared_ptr<IExpression> operand = nullptr;
                
                if (!match(")")) {
                    if (currentToken_.isOperator("*")) {
                        nextToken();
                    } else {
                        operand = parseExpression();
                    }
                    match(")");
                }
                
                return std::make_shared<AggregateExpression>(func, operand, distinct);
            } else {
                Vector<std::shared_ptr<IExpression>> args;
                if (!match(")")) {
                    while (true) {
                        args.push_back(parseExpression());
                        if (!match(",")) break;
                    }
                    match(")");
                }
                return std::make_shared<FunctionExpression>(ident, args);
            }
        }
        
        return std::make_shared<ColumnExpression>(ident);
    }
    
    auto val = parseValue();
    return std::make_shared<LiteralExpression>(val);
}

Vector<Value> Parser::parseValueList() {
    Vector<Value> values;
    if (!match("(")) return values;
    
    while (!match(")")) {
        values.push_back(parseValue());
        if (!match(",")) break;
    }
    return values;
}

Value Parser::parseValue() {
    auto val = consumeValue();
    if (val) return *val;
    return Value::Null();
}

DataType Parser::parseDataType() {
    if (match("INT") || match("INTEGER")) {
        return DataType::INT32;
    }
    if (match("BIGINT")) {
        return DataType::INT64;
    }
    if (match("SMALLINT")) {
        return DataType::INT16;
    }
    if (match("TINYINT")) {
        return DataType::INT8;
    }
    if (match("FLOAT") || match("REAL")) {
        return DataType::FLOAT32;
    }
    if (match("DOUBLE")) {
        return DataType::FLOAT64;
    }
    if (match("BOOLEAN") || match("BOOL")) {
        return DataType::BOOLEAN;
    }
    if (match("VARCHAR") || match("CHAR") || match("TEXT") || match("STRING")) {
        if (match("(")) {
            while (!match(")") && currentToken_.type() != Token::Type::END) {
                nextToken();
            }
        }
        return DataType::STRING;
    }
    if (match("DATE")) {
        return DataType::DATE;
    }
    if (match("DATETIME") || match("TIMESTAMP")) {
        return DataType::DATETIME;
    }
    if (match("BINARY") || match("BLOB")) {
        return DataType::BINARY;
    }
    return DataType::INT32;
}

Status Parser::parse(SQLStatement& stmt) {
    stmt.originalSQL = lexer_.input();
    
    if (match("SELECT")) {
        stmt.type = StatementType::SELECT;
        return parseSelect(stmt.select);
    }
    if (match("INSERT")) {
        stmt.type = StatementType::INSERT;
        return parseInsert(stmt.insert);
    }
    if (match("UPDATE")) {
        stmt.type = StatementType::UPDATE;
        return parseUpdate(stmt.update);
    }
    if (match("DELETE")) {
        stmt.type = StatementType::DELETE;
        return parseDelete(stmt.delete_);
    }
    if (match("CREATE")) {
        if (match("TABLE")) {
            stmt.type = StatementType::CREATE_TABLE;
            return parseCreateTable(stmt.createTable);
        }
        if (match("INDEX") || (match("UNIQUE") && match("INDEX"))) {
            stmt.type = StatementType::CREATE_INDEX;
            return parseCreateIndex(stmt.createIndex);
        }
        if (match("DATABASE") || match("SCHEMA")) {
            stmt.type = StatementType::CREATE_DATABASE;
            return parseCreateDatabase(stmt.createDatabase);
        }
        return error("Expected TABLE, INDEX, or DATABASE after CREATE");
    }
    if (match("DROP")) {
        if (match("TABLE")) {
            stmt.type = StatementType::DROP_TABLE;
            return parseDropTable(stmt.dropTable);
        }
        if (match("INDEX")) {
            stmt.type = StatementType::DROP_INDEX;
            return parseDropIndex(stmt.dropIndex);
        }
        if (match("DATABASE") || match("SCHEMA")) {
            stmt.type = StatementType::DROP_DATABASE;
            return Status::OK();
        }
        return error("Expected TABLE, INDEX, or DATABASE after DROP");
    }
    if (match("USE")) {
        stmt.type = StatementType::USE_DATABASE;
        return parseUseDatabase(stmt.useDatabase);
    }
    if (match("SHOW")) {
        if (match("DATABASES") || match("SCHEMAS")) {
            stmt.type = StatementType::SHOW_DATABASES;
            return Status::OK();
        }
        if (match("TABLES")) {
            stmt.type = StatementType::SHOW_TABLES;
            return Status::OK();
        }
        if (match("COLUMNS") || match("FIELDS")) {
            stmt.type = StatementType::SHOW_COLUMNS;
            match("FROM");
            return parseShowColumns(stmt.showColumns);
        }
        return error("Expected DATABASES, TABLES, or COLUMNS after SHOW");
    }
    if (match("DESCRIBE") || match("DESC")) {
        stmt.type = StatementType::SHOW_COLUMNS;
        return parseShowColumns(stmt.showColumns);
    }
    if (match("TRUNCATE")) {
        stmt.type = StatementType::TRUNCATE;
        return parseTruncate(stmt.truncate);
    }
    
    return error("Unexpected token: " + currentToken_.value());
}

Status Parser::parseSelect(SelectStatement& stmt) {
    stmt.distinct = match("DISTINCT") || match("ALL");
    
    if (match("*")) {
        SelectItem item;
        item.isStar = true;
        item.name = "*";
        stmt.selectItems.push_back(item);
    } else {
        do {
            SelectItem item;
            item.isStar = false;
            item.expression = parseExpression();
            item.name = item.expression->toString();
            
            if (match("AS")) {
                auto alias = consumeIdentifier();
                if (alias) {
                    item.alias = *alias;
                }
            } else if (currentToken_.type() == Token::Type::IDENTIFIER) {
                item.alias = currentToken_.value();
                nextToken();
            }
            
            stmt.selectItems.push_back(item);
        } while (match(","));
    }
    
    if (match("FROM")) {
        auto tableName = consumeIdentifier();
        if (tableName) {
            stmt.fromTable = *tableName;
            
            if (currentToken_.type() == Token::Type::IDENTIFIER && 
                !currentToken_.isKeyword("WHERE") && 
                !currentToken_.isKeyword("GROUP") &&
                !currentToken_.isKeyword("ORDER") &&
                !currentToken_.isKeyword("LIMIT") &&
                !currentToken_.isKeyword("JOIN")) {
                stmt.fromAlias = currentToken_.value();
                nextToken();
            }
        }
    }
    
    while (match("JOIN") || match("INNER") || match("LEFT") || 
           match("RIGHT") || match("FULL") || match("CROSS")) {
        JoinClause join;
        if (prevToken_.toUpper() == "INNER") {
            join.joinType = "INNER";
            match("JOIN");
        } else if (prevToken_.toUpper() == "LEFT") {
            join.joinType = "LEFT";
            match("OUTER");
            match("JOIN");
        } else if (prevToken_.toUpper() == "RIGHT") {
            join.joinType = "RIGHT";
            match("OUTER");
            match("JOIN");
        } else if (prevToken_.toUpper() == "FULL") {
            join.joinType = "FULL";
            match("OUTER");
            match("JOIN");
        } else if (prevToken_.toUpper() == "CROSS") {
            join.joinType = "CROSS";
            match("JOIN");
        } else {
            join.joinType = "INNER";
        }
        
        auto tableName = consumeIdentifier();
        if (tableName) {
            join.tableName = *tableName;
        }
        
        if (currentToken_.type() == Token::Type::IDENTIFIER && 
            !currentToken_.isKeyword("ON") && !currentToken_.isKeyword("USING")) {
            join.alias = currentToken_.value();
            nextToken();
        }
        
        if (match("ON")) {
            join.condition = parseExpression();
        }
        
        stmt.joins.push_back(join);
    }
    
    if (match("WHERE")) {
        stmt.whereClause = parseExpression();
    }
    
    if (match("GROUP")) {
        if (!match("BY")) {
            return error("Expected BY after GROUP");
        }
        do {
            stmt.groupBy.push_back(parseExpression());
        } while (match(","));
    }
    
    if (match("HAVING")) {
        stmt.havingClause = parseExpression();
    }
    
    if (match("ORDER")) {
        if (!match("BY")) {
            return error("Expected BY after ORDER");
        }
        do {
            OrderByItem item;
            item.expression = parseExpression();
            if (item.expression->type() == ExpressionType::COLUMN) {
                auto colExpr = std::dynamic_pointer_cast<ColumnExpression>(item.expression);
                if (colExpr) {
                    item.columnName = colExpr->columnName();
                }
            }
            
            if (match("ASC")) {
                item.ascending = true;
            } else if (match("DESC")) {
                item.ascending = false;
            } else {
                item.ascending = true;
            }
            stmt.orderBy.push_back(item);
        } while (match(","));
    }
    
    if (match("LIMIT")) {
        auto val = consumeValue();
        if (val) {
            stmt.limit = val->toInt64();
        }
    }
    
    if (match("OFFSET")) {
        auto val = consumeValue();
        if (val) {
            stmt.offset = val->toInt64();
        }
    }
    
    return Status::OK();
}

Status Parser::parseInsert(InsertStatement& stmt) {
    match("INTO");
    
    auto tableName = consumeIdentifier();
    if (tableName) {
        stmt.tableName = *tableName;
    }
    
    if (match("(")) {
        do {
            auto colName = consumeIdentifier();
            if (colName) {
                stmt.columns.push_back(*colName);
            }
        } while (match(","));
        if (!match(")")) {
            return error("Expected ')' after column list");
        }
    }
    
    if (match("VALUES")) {
        while (match("(")) {
            Vector<Value> row;
            do {
                row.push_back(parseValue());
            } while (match(","));
            if (!match(")")) {
                return error("Expected ')' after value list");
            }
            stmt.values.push_back(row);
            
            if (!match(",")) break;
        }
    }
    
    return Status::OK();
}

Status Parser::parseUpdate(UpdateStatement& stmt) {
    auto tableName = consumeIdentifier();
    if (tableName) {
        stmt.tableName = *tableName;
    }
    
    if (!match("SET")) {
        return error("Expected SET after table name in UPDATE");
    }
    
    do {
        auto colName = consumeIdentifier();
        if (!colName) {
            return error("Expected column name");
        }
        
        if (!match("=")) {
            return error("Expected '=' after column name");
        }
        
        auto expr = parseExpression();
        stmt.assignments[*colName] = expr;
        
    } while (match(","));
    
    if (match("WHERE")) {
        stmt.whereClause = parseExpression();
    }
    
    return Status::OK();
}

Status Parser::parseDelete(DeleteStatement& stmt) {
    match("FROM");
    
    auto tableName = consumeIdentifier();
    if (tableName) {
        stmt.tableName = *tableName;
    }
    
    if (match("WHERE")) {
        stmt.whereClause = parseExpression();
    }
    
    return Status::OK();
}

Status Parser::parseCreateTable(CreateTableStatement& stmt) {
    stmt.ifNotExists = match("IF") && match("NOT") && match("EXISTS");
    
    auto tableName = consumeIdentifier();
    if (tableName) {
        stmt.tableName = *tableName;
    }
    
    if (!match("(")) {
        return error("Expected '(' after table name");
    }
    
    while (!match(")")) {
        ColumnSchema col;
        
        auto colName = consumeIdentifier();
        if (colName) {
            col.name = *colName;
        }
        
        col.type = parseDataType();
        
        while (currentToken_.isKeyword("NOT") || currentToken_.isKeyword("NULL") ||
               currentToken_.isKeyword("DEFAULT") || currentToken_.isKeyword("COMMENT") ||
               currentToken_.isKeyword("PRIMARY") || currentToken_.isKeyword("AUTO_INCREMENT")) {
            if (match("NOT") && match("NULL")) {
                col.nullable = false;
            } else if (match("NULL")) {
                col.nullable = true;
            } else if (match("DEFAULT")) {
                auto val = parseValue();
                col.defaultValue = val.toString();
            } else if (match("COMMENT")) {
                auto val = parseValue();
                col.comment = val.toString();
            } else if (match("PRIMARY") && match("KEY")) {
                col.isPrimaryKey = true;
                stmt.primaryKeys.push_back(col.name);
            } else if (match("AUTO_INCREMENT")) {
            } else {
                nextToken();
            }
        }
        
        stmt.columns.push_back(col);
        
        if (match(",")) {
            if (match("PRIMARY") && match("KEY")) {
                if (match("(")) {
                    while (!match(")")) {
                        auto keyCol = consumeIdentifier();
                        if (keyCol) {
                            stmt.primaryKeys.push_back(*keyCol);
                        }
                        if (!match(",")) break;
                    }
                }
                match(",");
            }
        } else {
            break;
        }
    }
    
    return Status::OK();
}

Status Parser::parseDropTable(DropTableStatement& stmt) {
    stmt.ifExists = match("IF") && match("EXISTS");
    
    auto tableName = consumeIdentifier();
    if (tableName) {
        stmt.tableName = *tableName;
    }
    
    return Status::OK();
}

Status Parser::parseCreateIndex(CreateIndexStatement& stmt) {
    stmt.unique = prevToken_.toUpper() == "UNIQUE";
    
    auto indexName = consumeIdentifier();
    if (indexName) {
        stmt.indexName = *indexName;
    }
    
    if (match("ON")) {
        auto tableName = consumeIdentifier();
        if (tableName) {
            stmt.tableName = *tableName;
        }
        
        if (match("(")) {
            while (!match(")")) {
                auto colName = consumeIdentifier();
                if (colName) {
                    stmt.columns.push_back(*colName);
                }
                if (!match(",")) break;
            }
        }
    }
    
    return Status::OK();
}

Status Parser::parseDropIndex(DropIndexStatement& stmt) {
    auto indexName = consumeIdentifier();
    if (indexName) {
        stmt.indexName = *indexName;
    }
    
    if (match("ON")) {
        auto tableName = consumeIdentifier();
        if (tableName) {
            stmt.tableName = *tableName;
        }
    }
    
    return Status::OK();
}

Status Parser::parseCreateDatabase(CreateDatabaseStatement& stmt) {
    stmt.ifNotExists = match("IF") && match("NOT") && match("EXISTS");
    
    auto dbName = consumeIdentifier();
    if (dbName) {
        stmt.dbName = *dbName;
    }
    
    return Status::OK();
}

Status Parser::parseUseDatabase(UseDatabaseStatement& stmt) {
    auto dbName = consumeIdentifier();
    if (dbName) {
        stmt.dbName = *dbName;
    }
    
    return Status::OK();
}

Status Parser::parseShowColumns(ShowColumnsStatement& stmt) {
    if (match("FROM") || match("IN")) {
        auto tableName = consumeIdentifier();
        if (tableName) {
            stmt.tableName = *tableName;
        }
    }
    
    return Status::OK();
}

Status Parser::parseTruncate(TruncateStatement& stmt) {
    match("TABLE");
    
    auto tableName = consumeIdentifier();
    if (tableName) {
        stmt.tableName = *tableName;
    }
    
    return Status::OK();
}

Status SQLParser::parse(const String& sql, SQLStatement& stmt) {
    Parser parser(sql);
    return parser.parse(stmt);
}

Status SQLParser::parseAll(const String& sql, Vector<SQLStatement>& stmts) {
    size_t pos = 0;
    while (pos < sql.size()) {
        size_t semicolon = sql.find(';', pos);
        String stmtSql;
        
        if (semicolon == String::npos) {
            stmtSql = sql.substr(pos);
            pos = sql.size();
        } else {
            stmtSql = sql.substr(pos, semicolon - pos);
            pos = semicolon + 1;
        }
        
        bool isEmpty = true;
        for (char c : stmtSql) {
            if (!std::isspace(static_cast<unsigned char>(c))) {
                isEmpty = false;
                break;
            }
        }
        if (isEmpty) continue;
        
        SQLStatement stmt;
        Status status = parse(stmtSql, stmt);
        if (!status.ok()) return status;
        
        stmts.push_back(stmt);
    }
    return Status::OK();
}

}
