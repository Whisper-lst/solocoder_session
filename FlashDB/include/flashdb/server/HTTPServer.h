#ifndef FLASHDB_HTTP_SERVER_H
#define FLASHDB_HTTP_SERVER_H

#include "flashdb/core/Common.h"
#include "flashdb/sql/QueryExecutor.h"
#include <functional>
#include <map>
#include <thread>
#include <mutex>
#include <condition_variable>
#include <queue>
#include <atomic>

namespace flashdb {
namespace http {

struct HTTPRequest {
    String method;
    String path;
    String protocol;
    std::map<String, String> headers;
    String body;
    std::map<String, String> queryParams;
    String clientIP;
};

struct HTTPResponse {
    i32 statusCode;
    String statusText;
    std::map<String, String> headers;
    String body;
    
    HTTPResponse() : statusCode(200), statusText("OK") {}
    
    static HTTPResponse OK(const String& body = "", const String& contentType = "application/json") {
        HTTPResponse resp;
        resp.statusCode = 200;
        resp.statusText = "OK";
        resp.headers["Content-Type"] = contentType;
        resp.body = body;
        return resp;
    }
    
    static HTTPResponse Error(i32 code, const String& message) {
        HTTPResponse resp;
        resp.statusCode = code;
        resp.statusText = message;
        resp.headers["Content-Type"] = "application/json";
        resp.body = "{\"error\": \"" + message + "\"}";
        return resp;
    }
    
    static HTTPResponse NotFound() {
        return Error(404, "Not Found");
    }
    
    static HTTPResponse BadRequest(const String& msg = "Bad Request") {
        return Error(400, msg);
    }
    
    static HTTPResponse InternalError(const String& msg = "Internal Server Error") {
        return Error(500, msg);
    }
};

using HTTPHandler = std::function<HTTPResponse(const HTTPRequest&)>;

class HTTPRouter {
public:
    void addRoute(const String& method, const String& path, HTTPHandler handler);
    Optional<HTTPHandler> findRoute(const String& method, const String& path) const;
    
    void get(const String& path, HTTPHandler handler);
    void post(const String& path, HTTPHandler handler);
    void put(const String& path, HTTPHandler handler);
    void del(const String& path, HTTPHandler handler);

private:
    struct Route {
        String method;
        String path;
        HTTPHandler handler;
    };
    
    Vector<Route> routes_;
};

class HTTPServer {
public:
    HTTPServer();
    ~HTTPServer();
    
    Status start(u16 port, const String& bindAddress = "127.0.0.1");
    void stop();
    bool isRunning() const;
    
    void setExecutor(QueryExecutor* executor) { executor_ = executor; }
    HTTPRouter& router() { return router_; }
    
    u16 port() const { return port_; }
    const String& bindAddress() const { return bindAddress_; }
    
    void setThreadCount(u32 count) { threadCount_ = count; }
    void setStaticFilesDir(const String& dir) { staticFilesDir_ = dir; }

private:
    HTTPRouter router_;
    QueryExecutor* executor_;
    u16 port_;
    String bindAddress_;
    u32 threadCount_;
    String staticFilesDir_;
    
    std::atomic<bool> running_;
    std::vector<std::thread> workerThreads_;
    std::queue<int> connectionQueue_;
    std::mutex queueMutex_;
    std::condition_variable queueCV_;
    
    int serverSocket_;
    
    void workerThread();
    void handleClient(int clientSocket);
    Optional<HTTPRequest> parseRequest(const String& raw);
    String serializeResponse(const HTTPResponse& resp);
    Optional<HTTPResponse> serveStaticFile(const HTTPRequest& req);
    
    void setupRoutes();
};

class APIServer {
public:
    APIServer();
    ~APIServer();
    
    Status start(u16 port = 8080);
    void stop();
    bool isRunning() const;
    
    void setStorageEngine(StorageEngine* storage);
    void setExecutor(QueryExecutor* executor);
    
    HTTPResponse handleQuery(const HTTPRequest& req);
    HTTPResponse handleTables(const HTTPRequest& req);
    HTTPResponse handleTableInfo(const HTTPRequest& req);
    HTTPResponse handleStats(const HTTPRequest& req);
    HTTPResponse handleDatabases(const HTTPRequest& req);
    HTTPResponse handleUseDatabase(const HTTPRequest& req);
    HTTPResponse handleInsert(const HTTPRequest& req);

private:
    HTTPServer server_;
    StorageEngine* storage_;
    QueryExecutor* executor_;
    
    String queryResultToJSON(const QueryResult& result);
    String tablesToJSON(const Vector<String>& tables);
    String statsToJSON(const DatabaseStats& stats);
};

}
}

#endif
