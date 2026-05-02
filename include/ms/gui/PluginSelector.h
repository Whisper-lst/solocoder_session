#pragma once

#include "ms/Core.h"
#include "ms/PluginManager.h"
#include <juce_gui_basics/juce_gui_basics.h>
#include <juce_audio_processors/juce_audio_processors.h>
#include <memory>
#include <vector>

namespace ms {
namespace gui {

class PluginSelector : public juce::Component,
                        public juce::TableListBoxModel,
                        public juce::Button::Listener,
                        public juce::ComboBox::Listener
{
public:
    enum class PluginFormat {
        All,
        VST3,
        VST2,
        AU,
        LV2
    };
    
    PluginSelector(PluginManager& pluginManager);
    ~PluginSelector() override;
    
    void resized() override;
    void paint(juce::Graphics& g) override;
    
    int getNumRows() override;
    void paintRowBackground(juce::Graphics& g, int rowNumber, int width, int height,
                             bool rowIsSelected) override;
    void paintCell(juce::Graphics& g, int rowNumber, int columnId,
                   int width, int height, bool rowIsSelected) override;
    
    void buttonClicked(juce::Button* button) override;
    void comboBoxChanged(juce::ComboBox* comboBox) override;
    
    void scanForPlugins();
    void scanDirectory(const juce::File& directory);
    void refreshPluginList();
    
    std::unique_ptr<juce::AudioPluginInstance> getSelectedPlugin(
        double sampleRate, int blockSize);
    
    const juce::PluginDescription* getSelectedDescription() const;
    
    class Listener
    {
    public:
        virtual ~Listener() = default;
        virtual void pluginSelected(const juce::PluginDescription& desc) = 0;
        virtual void pluginDoubleClicked(const juce::PluginDescription& desc) = 0;
    };
    
    void addListener(Listener* listener) { m_listeners.add(listener); }
    void removeListener(Listener* listener) { m_listeners.remove(listener); }
    
private:
    PluginManager& m_pluginManager;
    
    std::unique_ptr<juce::TableListBox> m_table;
    std::unique_ptr<juce::TextButton> m_scanButton;
    std::unique_ptr<juce::TextButton> m_addButton;
    std::unique_ptr<juce::ComboBox> m_formatFilter;
    std::unique_ptr<juce::ComboBox> m_typeFilter;
    
    std::vector<juce::PluginDescription> m_filteredPlugins;
    
    PluginFormat m_currentFormat = PluginFormat::All;
    PluginType m_currentType = PluginType::Effect;
    
    juce::ListenerList<Listener> m_listeners;
    
    void filterPlugins();
    bool matchesFilter(const juce::PluginDescription& desc) const;
    
    JUCE_DECLARE_NON_COPYABLE_WITH_LEAK_DETECTOR(PluginSelector)
};

}
}
