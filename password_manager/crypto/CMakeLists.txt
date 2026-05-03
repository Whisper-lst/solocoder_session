cmake_minimum_required(VERSION 3.10)
project(password_manager_crypto C)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED True)

find_package(OpenSSL REQUIRED)

add_library(pm_crypto SHARED
    aes_gcm.c
    pbkdf2.c
    secure_rand.c
    secure_mem.c
    crypto_module.c
)

target_include_directories(pm_crypto PUBLIC ${CMAKE_CURRENT_SOURCE_DIR})

target_link_libraries(pm_crypto PUBLIC OpenSSL::SSL OpenSSL::Crypto)

if(MSVC)
    target_compile_options(pm_crypto PRIVATE /W4)
else()
    target_compile_options(pm_crypto PRIVATE -Wall -Wextra -Wpedantic)
endif()

install(TARGETS pm_crypto DESTINATION lib)
install(FILES crypto_module.h DESTINATION include)
