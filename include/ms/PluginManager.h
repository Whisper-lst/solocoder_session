#pragma once

#include "ms/Core.h"
#include <juce_audio_processors/juce_audio_processors.h>
#include <vector>
#include <memory>
#include <string>

namespace ms {

class PluginManager
{
public:
    static PluginManager& getInstance();
    
    ~PluginManager();
    
    void initialize();
    void shutdown();
    
    juce::KnownPluginList& getPluginList() { return m_pluginList; }
    const juce::KnownPluginList& getPluginList() const { return m_pluginList; }
    
    std::vector<PluginInfo> getAvailablePlugins() const;
    std::vector<PluginInfo> getPluginsByType(PluginType type) const;
    
    std::unique_ptr<juce::AudioPluginInstance> createPlugin(
        const juce::String& identifier,
        double sampleRate,
        int blockSize);
    
    std::unique_ptr<juce::AudioPluginInstance> createPluginFromDescription(
        const juce::PluginDescription& desc,
        double sampleRate,
        int blockSize);
    
    bool scanDirectory(const juce::File& directory, bool recursive = true);
    void clearPluginList();
    
    void savePluginList();
    void loadPluginList();
    
private:
    PluginManager();
    
    juce::KnownPluginList m_pluginList;
    juce::AudioPluginFormatManager m_formatManager;
    
    bool m_initialized = false;
    
    JUCE_DECLARE_NON_COPYABLE_WITH_LEAK_DETECTOR(PluginManager)
};

}
