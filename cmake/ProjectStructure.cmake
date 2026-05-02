include_guard()

function(setup_project_structure)
    if(NOT DEFINED SRC_DIR)
        set(SRC_DIR ${CMAKE_CURRENT_SOURCE_DIR}/src)
    endif()
    
    if(NOT DEFINED INCLUDE_DIR)
        set(INCLUDE_DIR ${CMAKE_CURRENT_SOURCE_DIR}/include)
    endif()
    
    if(NOT DEFINED LIBS_DIR)
        set(LIBS_DIR ${CMAKE_CURRENT_SOURCE_DIR}/libs)
    endif()
    
    if(NOT DEFINED RESOURCES_DIR)
        set(RESOURCES_DIR ${CMAKE_CURRENT_SOURCE_DIR}/resources)
    endif()
    
    file(MAKE_DIRECTORY
        ${SRC_DIR}
        ${INCLUDE_DIR}
        ${LIBS_DIR}
        ${RESOURCES_DIR}
    )
    
    set(SRC_DIR ${SRC_DIR} PARENT_SCOPE)
    set(INCLUDE_DIR ${INCLUDE_DIR} PARENT_SCOPE)
    set(LIBS_DIR ${LIBS_DIR} PARENT_SCOPE)
    set(RESOURCES_DIR ${RESOURCES_DIR} PARENT_SCOPE)
endfunction()

function(group_sources target)
    get_target_property(SOURCES ${target} SOURCES)
    
    foreach(SOURCE IN LISTS SOURCES)
        get_filename_component(SOURCE_PATH ${SOURCE} ABSOLUTE)
        file(RELATIVE_PATH REL_PATH ${CMAKE_CURRENT_SOURCE_DIR} ${SOURCE_PATH})
        
        get_filename_component(PARENT_DIR ${REL_PATH} DIRECTORY)
        
        if(PARENT_DIR)
            string(REPLACE "/" "\\" GROUP_NAME ${PARENT_DIR})
            source_group("${GROUP_NAME}" FILES ${SOURCE})
        else()
            source_group("" FILES ${SOURCE})
        endif()
    endforeach()
endfunction()
