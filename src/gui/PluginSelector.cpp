#include "ms/gui/PluginSelector.h"
#include "ms/PluginManager.h"
#include <juce_core/juce_core.h>

namespace ms {
namespace gui {

PluginSelector::PluginSelector(PluginManager& pluginManager)
    : m_pluginManager(pluginManager)
{
    m_table = std::make_unique<juce::TableListBox>("Plugins", this);
    
    m_table->getHeader().addColumn("Name", 1, 150, 50, 300);
    m_table->getHeader().addColumn("Type", 2, 80, 50, 150);
    m_table->getHeader().addColumn("Format", 3, 80, 50, 150);
    m_table->getHeader().addColumn("Manufacturer", 4, 150, 50, 300);
    
    m_table->setRowHeight(22);
    addAndMakeVisible(m_table.get());
    
    m_scanButton = std::make_unique<juce::TextButton>("Scan Plugins");
    m_scanButton->addListener(this);
    addAndMakeVisible(m_scanButton.get());
    
    m_addButton = std::make_unique<juce::TextButton>("Add Plugin");
    m_addButton->addListener(this);
    addAndMakeVisible(m_addButton.get());
    
    m_formatFilter = std::make_unique<juce::ComboBox>("Format Filter");
    m_formatFilter->addItem("All Formats", 1);
    m_formatFilter->addItem("VST3", 2);
    m_formatFilter->addItem("VST2", 3);
    m_formatFilter->addItem("Audio Unit", 4);
    m_formatFilter->addItem("LV2", 5);
    m_formatFilter->setSelectedId(1, juce::dontSendNotification);
    m_formatFilter->addListener(this);
    addAndMakeVisible(m_formatFilter.get());
    
    m_typeFilter = std::make_unique<juce::ComboBox>("Type Filter");
    m_typeFilter->addItem("All Types", 1);
    m_typeFilter->addItem("Instruments", 2);
    m_typeFilter->addItem("Effects", 3);
    m_typeFilter->setSelectedId(1, juce::dontSendNotification);
    m_typeFilter->addListener(this);
    addAndMakeVisible(m_typeFilter.get());
    
    refreshPluginList();
    
    setSize(600, 400);
}

PluginSelector::~PluginSelector()
{
    m_table->setModel(nullptr);
}

void PluginSelector::resized()
{
    auto area = getLocalBounds();
    
    auto toolbar = area.removeFromTop(40);
    m_scanButton->setBounds(toolbar.removeFromLeft(100).reduced(5));
    toolbar.removeFromLeft(10);
    m_addButton->setBounds(toolbar.removeFromLeft(100).reduced(5));
    toolbar.removeFromLeft(10);
    m_formatFilter->setBounds(toolbar.removeFromLeft(120).reduced(5));
    toolbar.removeFromLeft(10);
    m_typeFilter->setBounds(toolbar.removeFromLeft(120).reduced(5));
    
    area.removeFromTop(5);
    m_table->setBounds(area);
}

void PluginSelector::paint(juce::Graphics& g)
{
    g.fillAll(getLookAndFeel().findColour(juce::ResizableWindow::backgroundColourId));
}

int PluginSelector::getNumRows()
{
    return static_cast<int>(m_filteredPlugins.size());
}

void PluginSelector::paintRowBackground(juce::Graphics& g, int rowNumber,
                                          int /*width*/, int /*height*/,
                                          bool rowIsSelected)
{
    if (rowIsSelected)
    {
        g.fillAll(getLookAndFeel().findColour(juce::TableListBox::selectedRowBackgroundColourId));
    }
    else
    {
        g.fillAll(getLookAndFeel().findColour(juce::ListBox::backgroundColourId));
    }
}

void PluginSelector::paintCell(juce::Graphics& g, int rowNumber, int columnId,
                                int width, int height, bool /*rowIsSelected*/)
{
    if (rowNumber < 0 || rowNumber >= static_cast<int>(m_filteredPlugins.size()))
        return;
    
    const auto& desc = m_filteredPlugins[rowNumber];
    
    g.setColour(getLookAndFeel().findColour(juce::ListBox::textColourId));
    g.setFont(juce::FontOptions(14.0f));
    
    juce::String text;
    switch (columnId)
    {
        case 1:
            text = desc.name;
            break;
        case 2:
            text = desc.isInstrument ? "Instrument" : "Effect";
            break;
        case 3:
            text = desc.pluginFormatName;
            break;
        case 4:
            text = desc.manufacturerName;
            break;
    }
    
    g.drawText(text, 4, 0, width - 8, height,
               juce::Justification::centredLeft, true);
}

void PluginSelector::buttonClicked(juce::Button* button)
{
    if (button == m_scanButton.get())
    {
        scanForPlugins();
    }
    else if (button == m_addButton.get())
    {
        const auto selected = m_table->getSelectedRow();
        if (selected >= 0 && selected < static_cast<int>(m_filteredPlugins.size()))
        {
            const auto& desc = m_filteredPlugins[selected];
            m_listeners.call([&](Listener& l) { l.pluginSelected(desc); });
        }
    }
}

void PluginSelector::comboBoxChanged(juce::ComboBox* comboBox)
{
    if (comboBox == m_formatFilter.get())
    {
        switch (m_formatFilter->getSelectedId())
        {
            case 1: m_currentFormat = PluginFormat::All; break;
            case 2: m_currentFormat = PluginFormat::VST3; break;
            case 3: m_currentFormat = PluginFormat::VST2; break;
            case 4: m_currentFormat = PluginFormat::AU; break;
            case 5: m_currentFormat = PluginFormat::LV2; break;
        }
        filterPlugins();
    }
    else if (comboBox == m_typeFilter.get())
    {
        switch (m_typeFilter->getSelectedId())
        {
            case 1: m_currentType = PluginType::Utility; break;
            case 2: m_currentType = PluginType::Instrument; break;
            case 3: m_currentType = PluginType::Effect; break;
        }
        filterPlugins();
    }
}

void PluginSelector::scanForPlugins()
{
    juce::FileChooser chooser("Select Plugin Directory",
                               juce::File::getSpecialLocation(juce::File::commonApplicationsDirectory));
    
    if (chooser.browseForDirectory())
    {
        scanDirectory(chooser.getResult());
    }
}

void PluginSelector::scanDirectory(const juce::File& directory)
{
    m_pluginManager.scanDirectory(directory, true);
    m_pluginManager.savePluginList();
    refreshPluginList();
}

void PluginSelector::refreshPluginList()
{
    filterPlugins();
}

bool PluginSelector::matchesFilter(const juce::PluginDescription& desc) const
{
    bool formatMatch = true;
    
    if (m_currentFormat != PluginFormat::All)
    {
        juce::String formatName;
        switch (m_currentFormat)
        {
            case PluginFormat::VST3: formatName = "VST3"; break;
            case PluginFormat::VST2: formatName = "VST"; break;
            case PluginFormat::AU: formatName = "AudioUnit"; break;
            case PluginFormat::LV2: formatName = "LV2"; break;
            default: break;
        }
        
        formatMatch = desc.pluginFormatName.containsIgnoreCase(formatName);
    }
    
    bool typeMatch = true;
    
    if (m_typeFilter->getSelectedId() == 2)
    {
        typeMatch = desc.isInstrument;
    }
    else if (m_typeFilter->getSelectedId() == 3)
    {
        typeMatch = !desc.isInstrument;
    }
    
    return formatMatch && typeMatch;
}

void PluginSelector::filterPlugins()
{
    m_filteredPlugins.clear();
    
    const auto& list = m_pluginManager.getPluginList();
    const auto allPlugins = list.getTypes();
    
    for (const auto& desc : allPlugins)
    {
        if (matchesFilter(desc))
        {
            m_filteredPlugins.push_back(desc);
        }
    }
    
    m_table->updateContent();
}

std::unique_ptr<juce::AudioPluginInstance> PluginSelector::getSelectedPlugin(
    double sampleRate, int blockSize)
{
    const auto selected = m_table->getSelectedRow();
    if (selected < 0 || selected >= static_cast<int>(m_filteredPlugins.size()))
        return nullptr;
    
    const auto& desc = m_filteredPlugins[selected];
    return m_pluginManager.createPluginFromDescription(desc, sampleRate, blockSize);
}

const juce::PluginDescription* PluginSelector::getSelectedDescription() const
{
    const auto selected = m_table->getSelectedRow();
    if (selected < 0 || selected >= static_cast<int>(m_filteredPlugins.size()))
        return nullptr;
    
    return &m_filteredPlugins[selected];
}

}
}
