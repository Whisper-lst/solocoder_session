cmake_minimum_required(VERSION 3.15)
project(FlashDB VERSION 1.0.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

if(MSVC)
    set(CMAKE_CXX_FLAGS "${CMAKE_CXX_FLAGS} /W3 /O2")
else()
    set(CMAKE_CXX_FLAGS "${CMAKE_CXX_FLAGS} -Wall -Wextra -O3 -march=native")
endif()

include_directories(${PROJECT_SOURCE_DIR}/include)

add_library(flashdb STATIC
    src/core/Column.cpp
    src/core/Table.cpp
    src/core/StorageEngine.cpp
    src/core/DataType.cpp
    src/sql/SQLParser.cpp
    src/sql/QueryExecutor.cpp
    src/sql/Expression.cpp
    src/persistence/WAL.cpp
    src/persistence/Snapshot.cpp
    src/server/HTTPServer.cpp
    src/api/FlashDBClient.cpp
)

find_package(Threads REQUIRED)
target_link_libraries(flashdb PRIVATE Threads::Threads)

add_executable(flashdb_server
    src/main.cpp
)
target_link_libraries(flashdb_server PRIVATE flashdb)

add_executable(flashdb_cli
    src/cli.cpp
)
target_link_libraries(flashdb_cli PRIVATE flashdb)

option(BUILD_TESTS "Build tests" OFF)
if(BUILD_TESTS)
    enable_testing()
    add_subdirectory(tests)
endif()

option(BUILD_EXAMPLES "Build examples" ON)
if(BUILD_EXAMPLES)
    add_subdirectory(examples)
endif()
