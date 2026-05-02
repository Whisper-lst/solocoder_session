cmake_minimum_required(VERSION 3.15)

set(CORE_SOURCES
    AudioEngine.cpp
    Track.cpp
    Project.cpp
    PluginManager.cpp
    Sampler.cpp
    TypingKeyboardSimulator.cpp
    MidiInputManager.cpp
    plugins/Synthesizer.cpp
    plugins/Gain.cpp
    plugins/Delay.cpp
    gui/MixerPanel.cpp
    gui/PluginSelector.cpp
    gui/MidiKeyboard.cpp
)

set(GUI_SOURCES
    MainWindow.cpp
    Main.cpp
)

set(CORE_HEADERS
    ${INCLUDE_DIR}/ms/Core.h
    ${INCLUDE_DIR}/ms/AudioEngine.h
    ${INCLUDE_DIR}/ms/Track.h
    ${INCLUDE_DIR}/ms/Project.h
    ${INCLUDE_DIR}/ms/PluginManager.h
    ${INCLUDE_DIR}/ms/Sampler.h
    ${INCLUDE_DIR}/ms/TypingKeyboardSimulator.h
    ${INCLUDE_DIR}/ms/MidiInputManager.h
    ${INCLUDE_DIR}/ms/plugins/Synthesizer.h
    ${INCLUDE_DIR}/ms/plugins/Gain.h
    ${INCLUDE_DIR}/ms/plugins/Delay.h
    ${INCLUDE_DIR}/ms/gui/MixerPanel.h
    ${INCLUDE_DIR}/ms/gui/PluginSelector.h
    ${INCLUDE_DIR}/ms/gui/MidiKeyboard.h
)

set(GUI_HEADERS
    ${INCLUDE_DIR}/ms/MainWindow.h
)

set(ALL_SOURCES
    ${CORE_SOURCES}
    ${GUI_SOURCES}
    ${CORE_HEADERS}
    ${GUI_HEADERS}
)

add_library(ms_core STATIC ${CORE_SOURCES} ${CORE_HEADERS})

target_include_directories(ms_core
    PUBLIC
        $<BUILD_INTERFACE:${INCLUDE_DIR}>
        $<INSTALL_INTERFACE:include>
)

target_link_libraries(ms_core
    PUBLIC
        juce::juce_audio_basics
        juce::juce_audio_devices
        juce::juce_audio_formats
        juce::juce_audio_processors
        juce::juce_core
        juce::juce_events
        juce::juce_graphics
        juce::juce_gui_basics
        juce::juce_gui_extra
)

target_compile_definitions(ms_core
    PUBLIC
        JUCE_STANDALONE_APPLICATION=1
        JUCE_USE_CURL=0
        JUCE_WEB_BROWSER=0
        JUCE_MODAL_LOOPS_PERMITTED=1
        JUCE_VST3_HOST=1
)

juce_generate_juce_header(ms_core)

add_executable(${PROJECT_NAME} ${GUI_SOURCES} ${GUI_HEADERS})

target_include_directories(${PROJECT_NAME}
    PRIVATE
        $<BUILD_INTERFACE:${INCLUDE_DIR}>
)

target_link_libraries(${PROJECT_NAME}
    PRIVATE
        ms_core
        juce::juce_audio_basics
        juce::juce_audio_devices
        juce::juce_audio_formats
        juce::juce_audio_processors
        juce::juce_core
        juce::juce_events
        juce::juce_graphics
        juce::juce_gui_basics
        juce::juce_gui_extra
)

target_compile_definitions(${PROJECT_NAME}
    PRIVATE
        JUCE_STANDALONE_APPLICATION=1
        JUCE_USE_CURL=0
        JUCE_WEB_BROWSER=0
        JUCE_MODAL_LOOPS_PERMITTED=1
        JUCE_VST3_HOST=1
)

juce_generate_juce_header(${PROJECT_NAME})

if(MSVC)
    set_target_properties(${PROJECT_NAME} PROPERTIES
        WIN32_EXECUTABLE TRUE
    )
endif()

if(APPLE)
    set_target_properties(${PROJECT_NAME} PROPERTIES
        MACOSX_BUNDLE TRUE
        MACOSX_BUNDLE_GUI_IDENTIFIER "com.musicstudio.app"
        MACOSX_BUNDLE_BUNDLE_VERSION ${PROJECT_VERSION}
        MACOSX_BUNDLE_SHORT_VERSION_STRING ${PROJECT_VERSION_MAJOR}.${PROJECT_VERSION_MINOR}
    )
endif()

group_sources(${PROJECT_NAME})
