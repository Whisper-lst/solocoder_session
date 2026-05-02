#pragma once

#include "ms/Core.h"
#include "ms/Project.h"
#include <juce_gui_basics/juce_gui_basics.h>
#include <memory>

namespace ms {

class MainWindow : public juce::DocumentWindow,
                   public juce::ChangeListener,
                   public juce::ApplicationCommandTarget
{
public:
    MainWindow(const juce::String& name);
    ~MainWindow() override;
    
    void closeButtonPressed() override;
    
    void changeListenerCallback(juce::ChangeBroadcaster* source) override;
    
    ApplicationCommandTarget* getNextCommandTarget() override;
    void getAllCommands(juce::Array<juce::CommandID>& commands) override;
    void getCommandInfo(juce::CommandID commandID,
                        juce::ApplicationCommandInfo& result) override;
    bool perform(const InvocationInfo& info) override;
    
    enum CommandIDs {
        newProject = 0x1000,
        openProject,
        saveProject,
        saveProjectAs,
        exportAudio,
        importAudio,
        importMidi,
        undo,
        redo,
        cut,
        copy,
        paste,
        selectAll,
        deleteSelection,
        duplicateSelection,
        play,
        stop,
        record,
        toggleLoop,
        setMetronome,
        openSettings,
        showPluginManager,
        addAudioTrack,
        addInstrumentTrack,
        removeTrack,
        openAbout,
        quitApplication
    };
    
private:
    juce::ApplicationCommandManager m_commandManager;
    
    std::unique_ptr<juce::MenuBarModel> m_menuBar;
    std::unique_ptr<juce::ToolBar> m_toolBar;
    
    std::shared_ptr<Project> m_project;
    
    void createMenuBar();
    void createToolBar();
    void setupKeyBindings();
    
    JUCE_DECLARE_NON_COPYABLE_WITH_LEAK_DETECTOR(MainWindow)
};

}
