#include "flashdb/server/HTTPServer.h"
#include <sstream>
#include <algorithm>
#include <cctype>

#ifdef _WIN32
#include <winsock2.h>
#include <ws2tcpip.h>
#pragma comment(lib, "ws2_32.lib")
#else
#include <sys/socket.h>
#include <netinet/in.h>
#include <arpa/inet.h>
#include <unistd.h>
#include <fcntl.h>
#endif

namespace flashdb {
namespace http {

void HTTPRouter::addRoute(const String& method, const String& path, HTTPHandler handler) {
    routes_.push_back({method, path, handler});
}

Optional<HTTPHandler> HTTPRouter::findRoute(const String& method, const String& path) const {
    for (const auto& route : routes_) {
        if (route.method == method && route.path == path) {
            return route.handler;
        }
    }
    return std::nullopt;
}

void HTTPRouter::get(const String& path, HTTPHandler handler) {
    addRoute("GET", path, handler);
}

void HTTPRouter::post(const String& path, HTTPHandler handler) {
    addRoute("POST", path, handler);
}

void HTTPRouter::put(const String& path, HTTPHandler handler) {
    addRoute("PUT", path, handler);
}

void HTTPRouter::del(const String& path, HTTPHandler handler) {
    addRoute("DELETE", path, handler);
}

HTTPServer::HTTPServer()
    : executor_(nullptr), port_(8080), bindAddress_("127.0.0.1"),
      threadCount_(4), running_(false), serverSocket_(-1) {}

HTTPServer::~HTTPServer() {
    stop();
}

Status HTTPServer::start(u16 port, const String& bindAddress) {
#ifdef _WIN32
    WSADATA wsaData;
    if (WSAStartup(MAKEWORD(2, 2), &wsaData) != 0) {
        return Status::IO_ERROR;
    }
#endif

    port_ = port;
    bindAddress_ = bindAddress;
    running_ = true;
    
    serverSocket_ = socket(AF_INET, SOCK_STREAM, IPPROTO_TCP);
    if (serverSocket_ < 0) {
        return Status::IO_ERROR;
    }
    
    int opt = 1;
    setsockopt(serverSocket_, SOL_SOCKET, SO_REUSEADDR, 
               reinterpret_cast<const char*>(&opt), sizeof(opt));
    
    sockaddr_in addr;
    std::memset(&addr, 0, sizeof(addr));
    addr.sin_family = AF_INET;
    addr.sin_port = htons(port_);
    inet_pton(AF_INET, bindAddress_.c_str(), &addr.sin_addr);
    
    if (bind(serverSocket_, reinterpret_cast<sockaddr*>(&addr), sizeof(addr)) < 0) {
#ifdef _WIN32
        closesocket(serverSocket_);
#else
        close(serverSocket_);
#endif
        return Status::IO_ERROR;
    }
    
    if (listen(serverSocket_, SOMAXCONN) < 0) {
#ifdef _WIN32
        closesocket(serverSocket_);
#else
        close(serverSocket_);
#endif
        return Status::IO_ERROR;
    }
    
    setupRoutes();
    
    for (u32 i = 0; i < threadCount_; ++i) {
        workerThreads_.emplace_back([this] { workerThread(); });
    }
    
    return Status::OK();
}

void HTTPServer::stop() {
    running_ = false;
    
    if (serverSocket_ >= 0) {
#ifdef _WIN32
        closesocket(serverSocket_);
#else
        close(serverSocket_);
#endif
        serverSocket_ = -1;
    }
    
    for (auto& thread : workerThreads_) {
        if (thread.joinable()) {
            thread.join();
        }
    }
    workerThreads_.clear();
    
#ifdef _WIN32
    WSACleanup();
#endif
}

bool HTTPServer::isRunning() const {
    return running_;
}

void HTTPServer::workerThread() {
    while (running_) {
        int clientSocket = -1;
        
        {
            std::unique_lock<std::mutex> lock(queueMutex_);
            queueCV_.wait_for(lock, std::chrono::milliseconds(100),
                [this] { return !connectionQueue_.empty() || !running_; });
            
            if (!running_) break;
            if (connectionQueue_.empty()) continue;
            
            clientSocket = connectionQueue_.front();
            connectionQueue_.pop();
        }
        
        if (clientSocket >= 0) {
            handleClient(clientSocket);
        }
    }
}

void HTTPServer::handleClient(int clientSocket) {
    const size_t BUFFER_SIZE = 65536;
    Vector<char> buffer(BUFFER_SIZE);
    String requestData;
    
    while (true) {
        int bytesRead = recv(clientSocket, buffer.data(), 
                              static_cast<int>(BUFFER_SIZE - 1), 0);
        if (bytesRead <= 0) {
            break;
        }
        buffer[bytesRead] = '\0';
        requestData += buffer.data();
        
        if (requestData.find("\r\n\r\n") != String::npos) {
            break;
        }
    }
    
    if (requestData.empty()) {
#ifdef _WIN32
        closesocket(clientSocket);
#else
        close(clientSocket);
#endif
        return;
    }
    
    auto req = parseRequest(requestData);
    HTTPResponse resp;
    
    if (!req) {
        resp = HTTPResponse::BadRequest("Invalid request");
    } else {
        auto staticResp = serveStaticFile(*req);
        if (staticResp) {
            resp = *staticResp;
        } else {
            auto handler = router_.findRoute(req->method, req->path);
            if (handler) {
                resp = (*handler)(*req);
            } else {
                resp = HTTPResponse::NotFound();
            }
        }
    }
    
    String response = serializeResponse(resp);
    send(clientSocket, response.c_str(), static_cast<int>(response.size()), 0);
    
#ifdef _WIN32
    closesocket(clientSocket);
#else
    close(clientSocket);
#endif
}

Optional<HTTPRequest> HTTPServer::parseRequest(const String& raw) {
    HTTPRequest req;
    std::istringstream iss(raw);
    String line;
    
    if (!std::getline(iss, line)) {
        return std::nullopt;
    }
    
    std::istringstream lineStream(line);
    if (!(lineStream >> req.method >> req.path >> req.protocol)) {
        return std::nullopt;
    }
    
    size_t queryPos = req.path.find('?');
    if (queryPos != String::npos) {
        String queryStr = req.path.substr(queryPos + 1);
        req.path = req.path.substr(0, queryPos);
        
        std::istringstream queryStream(queryStr);
        String param;
        while (std::getline(queryStream, param, '&')) {
            size_t eqPos = param.find('=');
            if (eqPos != String::npos) {
                String key = param.substr(0, eqPos);
                String value = param.substr(eqPos + 1);
                req.queryParams[key] = value;
            }
        }
    }
    
    while (std::getline(iss, line) && line != "\r" && !line.empty()) {
        if (line.back() == '\r') {
            line.pop_back();
        }
        size_t colonPos = line.find(':');
        if (colonPos != String::npos) {
            String key = line.substr(0, colonPos);
            String value = line.substr(colonPos + 1);
            value.erase(0, value.find_first_not_of(" \t"));
            req.headers[key] = value;
        }
    }
    
    return req;
}

String HTTPServer::serializeResponse(const HTTPResponse& resp) {
    std::ostringstream oss;
    
    oss << "HTTP/1.1 " << resp.statusCode << " " << resp.statusText << "\r\n";
    
    oss << "Connection: close\r\n";
    oss << "Access-Control-Allow-Origin: *\r\n";
    oss << "Access-Control-Allow-Methods: GET, POST, PUT, DELETE, OPTIONS\r\n";
    oss << "Access-Control-Allow-Headers: Content-Type\r\n";
    
    for (const auto& [key, value] : resp.headers) {
        oss << key << ": " << value << "\r\n";
    }
    
    oss << "Content-Length: " << resp.body.size() << "\r\n";
    oss << "\r\n";
    oss << resp.body;
    
    return oss.str();
}

Optional<HTTPResponse> HTTPServer::serveStaticFile(const HTTPRequest& req) {
    if (staticFilesDir_.empty()) return std::nullopt;
    if (req.method != "GET") return std::nullopt;
    
    String filePath = req.path;
    if (filePath == "/") {
        filePath = "/index.html";
    }
    
    String fullPath = staticFilesDir_ + filePath;
    
    FILE* f = nullptr;
#ifdef _WIN32
    fopen_s(&f, fullPath.c_str(), "rb");
#else
    f = fopen(fullPath.c_str(), "rb");
#endif
    
    if (!f) return std::nullopt;
    
    fseek(f, 0, SEEK_END);
    long size = ftell(f);
    fseek(f, 0, SEEK_SET);
    
    String content(static_cast<size_t>(size), '\0');
    fread(&content[0], 1, static_cast<size_t>(size), f);
    fclose(f);
    
    HTTPResponse resp;
    resp.statusCode = 200;
    resp.statusText = "OK";
    resp.body = content;
    
    String ext;
    size_t dotPos = filePath.find_last_of('.');
    if (dotPos != String::npos) {
        ext = filePath.substr(dotPos);
        std::transform(ext.begin(), ext.end(), ext.begin(),
                       [](char c) { return static_cast<char>(std::tolower(c)); });
    }
    
    if (ext == ".html" || ext == ".htm") {
        resp.headers["Content-Type"] = "text/html; charset=utf-8";
    } else if (ext == ".css") {
        resp.headers["Content-Type"] = "text/css; charset=utf-8";
    } else if (ext == ".js") {
        resp.headers["Content-Type"] = "application/javascript; charset=utf-8";
    } else if (ext == ".json") {
        resp.headers["Content-Type"] = "application/json; charset=utf-8";
    } else if (ext == ".png") {
        resp.headers["Content-Type"] = "image/png";
    } else if (ext == ".jpg" || ext == ".jpeg") {
        resp.headers["Content-Type"] = "image/jpeg";
    } else if (ext == ".gif") {
        resp.headers["Content-Type"] = "image/gif";
    } else if (ext == ".svg") {
        resp.headers["Content-Type"] = "image/svg+xml";
    } else if (ext == ".ico") {
        resp.headers["Content-Type"] = "image/x-icon";
    } else {
        resp.headers["Content-Type"] = "application/octet-stream";
    }
    
    return resp;
}

void HTTPServer::setupRoutes() {
}

APIServer::APIServer() : storage_(&StorageEngine::instance()) {}

APIServer::~APIServer() {
    stop();
}

Status APIServer::start(u16 port) {
    server_.setExecutor(&executor_);
    
    server_.router().post("/api/query", [this](const HTTPRequest& req) {
        return handleQuery(req);
    });
    
    server_.router().get("/api/tables", [this](const HTTPRequest& req) {
        return handleTables(req);
    });
    
    server_.router().get("/api/table/:name", [this](const HTTPRequest& req) {
        return handleTableInfo(req);
    });
    
    server_.router().get("/api/stats", [this](const HTTPRequest& req) {
        return handleStats(req);
    });
    
    server_.router().get("/api/databases", [this](const HTTPRequest& req) {
        return handleDatabases(req);
    });
    
    server_.router().post("/api/database/use", [this](const HTTPRequest& req) {
        return handleUseDatabase(req);
    });
    
    server_.router().post("/api/insert", [this](const HTTPRequest& req) {
        return handleInsert(req);
    });
    
    server_.router().get("/", [this](const HTTPRequest&) {
        HTTPResponse resp;
        resp.statusCode = 302;
        resp.statusText = "Found";
        resp.headers["Location"] = "/index.html";
        return resp;
    });
    
    return server_.start(port, "0.0.0.0");
}

void APIServer::stop() {
    server_.stop();
}

bool APIServer::isRunning() const {
    return server_.isRunning();
}

void APIServer::setStorageEngine(StorageEngine* storage) {
    storage_ = storage;
}

void APIServer::setExecutor(QueryExecutor* executor) {
    if (executor) {
        executor_ = *executor;
    }
}

String APIServer::queryResultToJSON(const QueryResult& result) {
    std::ostringstream oss;
    oss << "{";
    oss << "\"success\": " << (result.success ? "true" : "false") << ",";
    
    if (!result.errorMessage.empty()) {
        oss << "\"error\": \"" << result.errorMessage << "\",";
    }
    
    oss << "\"columns\": [";
    for (size_t i = 0; i < result.columns.size(); ++i) {
        if (i > 0) oss << ",";
        oss << "{\"name\": \"" << result.columns[i].name << "\"}";
    }
    oss << "],";
    
    oss << "\"rows\": [";
    for (size_t r = 0; r < result.rows.size(); ++r) {
        if (r > 0) oss << ",";
        oss << "[";
        for (size_t c = 0; c < result.rows[r].size(); ++c) {
            if (c > 0) oss << ",";
            const auto& val = result.rows[r][c];
            if (val.isNull()) {
                oss << "null";
            } else {
                switch (val.type()) {
                    case DataType::STRING:
                        oss << "\"" << val.toString() << "\"";
                        break;
                    case DataType::BOOLEAN:
                        oss << (val.toBool() ? "true" : "false");
                        break;
                    case DataType::NULL_TYPE:
                        oss << "null";
                        break;
                    default:
                        oss << val.toString();
                }
            }
        }
        oss << "]";
    }
    oss << "],";
    
    oss << "\"rowCount\": " << result.rowCount << ",";
    oss << "\"affectedRows\": " << result.affectedRows << ",";
    oss << "\"executionTimeMs\": " << result.executionTimeMs;
    
    if (!result.message.empty()) {
        oss << ",\"message\": \"" << result.message << "\"";
    }
    
    oss << "}";
    return oss.str();
}

String APIServer::tablesToJSON(const Vector<String>& tables) {
    std::ostringstream oss;
    oss << "{\"tables\": [";
    for (size_t i = 0; i < tables.size(); ++i) {
        if (i > 0) oss << ",";
        oss << "\"" << tables[i] << "\"";
    }
    oss << "]}";
    return oss.str();
}

String APIServer::statsToJSON(const DatabaseStats& stats) {
    std::ostringstream oss;
    oss << "{";
    oss << "\"tableCount\": " << stats.tableCount << ",";
    oss << "\"totalRowCount\": " << stats.totalRowCount << ",";
    oss << "\"totalBytes\": " << stats.totalBytes << ",";
    oss << "\"queryCount\": " << stats.queryCount << ",";
    oss << "\"insertCount\": " << stats.insertCount << ",";
    oss << "\"updateCount\": " << stats.updateCount << ",";
    oss << "\"deleteCount\": " << stats.deleteCount;
    oss << "}";
    return oss.str();
}

HTTPResponse APIServer::handleQuery(const HTTPRequest& req) {
    size_t bodyStart = req.body.find('{');
    size_t bodyEnd = req.body.rfind('}');
    if (bodyStart == String::npos || bodyEnd == String::npos) {
        return HTTPResponse::BadRequest("Invalid JSON body");
    }
    String jsonBody = req.body.substr(bodyStart, bodyEnd - bodyStart + 1);
    
    size_t sqlPos = jsonBody.find("\"sql\"");
    if (sqlPos == String::npos) {
        return HTTPResponse::BadRequest("Missing 'sql' field");
    }
    
    size_t colonPos = jsonBody.find(':', sqlPos);
    if (colonPos == String::npos) {
        return HTTPResponse::BadRequest("Invalid JSON");
    }
    
    size_t quoteStart = jsonBody.find('"', colonPos);
    if (quoteStart == String::npos) {
        return HTTPResponse::BadRequest("Invalid JSON");
    }
    
    size_t quoteEnd = jsonBody.find('"', quoteStart + 1);
    while (quoteEnd != String::npos && jsonBody[quoteEnd - 1] == '\\') {
        quoteEnd = jsonBody.find('"', quoteEnd + 1);
    }
    
    if (quoteEnd == String::npos) {
        return HTTPResponse::BadRequest("Invalid JSON");
    }
    
    String sql = jsonBody.substr(quoteStart + 1, quoteEnd - quoteStart - 1);
    
    String unescaped;
    for (size_t i = 0; i < sql.size(); ++i) {
        if (sql[i] == '\\' && i + 1 < sql.size()) {
            char c = sql[++i];
            switch (c) {
                case 'n': unescaped += '\n'; break;
                case 't': unescaped += '\t'; break;
                case 'r': unescaped += '\r'; break;
                case '\\': unescaped += '\\'; break;
                case '"': unescaped += '"'; break;
                default: unescaped += c;
            }
        } else {
            unescaped += sql[i];
        }
    }
    
    QueryResult result = executor_.execute(unescaped);
    return HTTPResponse::OK(queryResultToJSON(result), "application/json");
}

HTTPResponse APIServer::handleTables(const HTTPRequest&) {
    auto tables = storage_->listTables();
    return HTTPResponse::OK(tablesToJSON(tables), "application/json");
}

HTTPResponse APIServer::handleTableInfo(const HTTPRequest& req) {
    String tableName;
    for (auto it = req.queryParams.begin(); it != req.queryParams.end(); ++it) {
        if (it->first == "name" || it->first.find("name") != String::npos) {
            tableName = it->second;
            break;
        }
    }
    
    if (tableName.empty()) {
        return HTTPResponse::BadRequest("Table name required");
    }
    
    auto table = storage_->getTable(tableName);
    if (!table) {
        return HTTPResponse::NotFound();
    }
    
    std::ostringstream oss;
    oss << "{";
    oss << "\"name\": \"" << table->name() << "\",";
    oss << "\"rowCount\": " << table->rowCount() << ",";
    oss << "\"columns\": [";
    
    const auto& schema = table->schema();
    for (size_t i = 0; i < schema.columns.size(); ++i) {
        if (i > 0) oss << ",";
        const auto& col = schema.columns[i];
        oss << "{";
        oss << "\"name\": \"" << col.name << "\",";
        oss << "\"type\": \"" << static_cast<i32>(col.type) << "\",";
        oss << "\"nullable\": " << (col.nullable ? "true" : "false");
        oss << "}";
    }
    
    oss << "]}";
    return HTTPResponse::OK(oss.str(), "application/json");
}

HTTPResponse APIServer::handleStats(const HTTPRequest&) {
    auto stats = storage_->getStats();
    return HTTPResponse::OK(statsToJSON(stats), "application/json");
}

HTTPResponse APIServer::handleDatabases(const HTTPRequest&) {
    auto dbs = storage_->listDatabases();
    std::ostringstream oss;
    oss << "{\"databases\": [";
    for (size_t i = 0; i < dbs.size(); ++i) {
        if (i > 0) oss << ",";
        oss << "\"" << dbs[i] << "\"";
    }
    oss << "]}";
    return HTTPResponse::OK(oss.str(), "application/json");
}

HTTPResponse APIServer::handleUseDatabase(const HTTPRequest& req) {
    size_t bodyStart = req.body.find('{');
    size_t bodyEnd = req.body.rfind('}');
    if (bodyStart == String::npos || bodyEnd == String::npos) {
        return HTTPResponse::BadRequest("Invalid JSON body");
    }
    String jsonBody = req.body.substr(bodyStart, bodyEnd - bodyStart + 1);
    
    size_t dbPos = jsonBody.find("\"database\"");
    if (dbPos == String::npos) {
        dbPos = jsonBody.find("\"db\"");
    }
    
    if (dbPos == String::npos) {
        return HTTPResponse::BadRequest("Missing database name");
    }
    
    size_t colonPos = jsonBody.find(':', dbPos);
    size_t quoteStart = jsonBody.find('"', colonPos);
    size_t quoteEnd = jsonBody.find('"', quoteStart + 1);
    
    if (quoteEnd == String::npos) {
        return HTTPResponse::BadRequest("Invalid JSON");
    }
    
    String dbName = jsonBody.substr(quoteStart + 1, quoteEnd - quoteStart - 1);
    
    if (storage_->selectDatabase(dbName)) {
        executor_.setCurrentDatabase(dbName);
        return HTTPResponse::OK("{\"success\":true,\"database\":\"" + dbName + "\"}", "application/json");
    }
    
    return HTTPResponse::Error(404, "Database not found");
}

HTTPResponse APIServer::handleInsert(const HTTPRequest&) {
    return HTTPResponse::Error(501, "Not implemented");
}

}
}
