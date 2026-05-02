add_executable(basic_usage
    basic_usage.cpp
)
target_link_libraries(basic_usage PRIVATE flashdb)

add_executable(query_builder
    query_builder.cpp
)
target_link_libraries(query_builder PRIVATE flashdb)

add_executable(analytics_demo
    analytics_demo.cpp
)
target_link_libraries(analytics_demo PRIVATE flashdb)
