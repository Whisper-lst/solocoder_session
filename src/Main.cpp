#include "ms/MainWindow.h"
#include "ms/AudioEngine.h"
#include "ms/PluginManager.h"
#include <juce_events/juce_events.h>
#include <juce_gui_basics/juce_gui_basics.h>

namespace ms {

class MusicStudioApplication : public juce::JUCEApplication
{
public:
    const juce::String getApplicationName() override { return "Music Studio"; }
    const juce::String getApplicationVersion() override { return "1.0.0"; }
    
    bool moreThanOneInstanceAllowed() override { return true; }
    
    void initialise(const juce::String& commandLine) override
    {
        juce::ignoreUnused(commandLine);
        
        PluginManager::getInstance().initialize();
        
        m_mainWindow = std::make_unique<MainWindow>(getApplicationName());
    }
    
    void shutdown() override
    {
        m_mainWindow.reset();
        
        PluginManager::getInstance().shutdown();
        AudioEngine::getInstance().shutdown();
    }
    
    void systemRequestedQuit() override
    {
        quit();
    }
    
    void anotherInstanceStarted(const juce::String& commandLine) override
    {
        juce::ignoreUnused(commandLine);
    }
    
private:
    std::unique_ptr<MainWindow> m_mainWindow;
};

START_JUCE_APPLICATION(MusicStudioApplication)

}
