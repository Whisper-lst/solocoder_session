#include "ms/PluginManager.h"
#include <juce_core/juce_core.h>

namespace ms {

PluginManager& PluginManager::getInstance()
{
    static PluginManager instance;
    return instance;
}

PluginManager::PluginManager()
{
}

PluginManager::~PluginManager()
{
    shutdown();
}

void PluginManager::initialize()
{
    if (m_initialized)
        return;
    
    m_formatManager.addDefaultFormats();
    loadPluginList();
    
    m_initialized = true;
    DBG("PluginManager initialized");
}

void PluginManager::shutdown()
{
    if (!m_initialized)
        return;
    
    savePluginList();
    m_initialized = false;
    DBG("PluginManager shutdown");
}

std::vector<PluginInfo> PluginManager::getAvailablePlugins() const
{
    std::vector<PluginInfo> result;
    
    auto descriptions = m_pluginList.getTypes();
    for (const auto& desc : descriptions)
    {
        PluginInfo info;
        info.name = desc.name.toStdString();
        info.identifier = desc.fileOrIdentifier.toStdString();
        
        if (desc.isInstrument)
            info.type = PluginType::Instrument;
        else
            info.type = PluginType::Effect;
        
        result.push_back(info);
    }
    
    return result;
}

std::vector<PluginInfo> PluginManager::getPluginsByType(PluginType type) const
{
    std::vector<PluginInfo> result;
    
    auto descriptions = m_pluginList.getTypes();
    for (const auto& desc : descriptions)
    {
        PluginType pluginType;
        if (desc.isInstrument)
            pluginType = PluginType::Instrument;
        else
            pluginType = PluginType::Effect;
        
        if (pluginType == type)
        {
            PluginInfo info;
            info.name = desc.name.toStdString();
            info.identifier = desc.fileOrIdentifier.toStdString();
            info.type = type;
            
            result.push_back(info);
        }
    }
    
    return result;
}

std::unique_ptr<juce::AudioPluginInstance> PluginManager::createPlugin(
    const juce::String& identifier,
    double sampleRate,
    int blockSize)
{
    auto descriptions = m_pluginList.getTypes();
    for (const auto& desc : descriptions)
    {
        if (desc.fileOrIdentifier == identifier)
        {
            return createPluginFromDescription(desc, sampleRate, blockSize);
        }
    }
    
    DBG("Plugin not found: " << identifier);
    return nullptr;
}

std::unique_ptr<juce::AudioPluginInstance> PluginManager::createPluginFromDescription(
    const juce::PluginDescription& desc,
    double sampleRate,
    int blockSize)
{
    juce::String errorMessage;
    auto plugin = m_formatManager.createPluginInstance(desc, sampleRate, blockSize, errorMessage);
    
    if (plugin)
    {
        DBG("Plugin created: " << desc.name);
    }
    else
    {
        DBG("Failed to create plugin: " << errorMessage);
    }
    
    return plugin;
}

bool PluginManager::scanDirectory(const juce::File& directory, bool recursive)
{
    if (!directory.isDirectory())
        return false;
    
    juce::OwnedArray<juce::PluginDescription> foundPlugins;
    
    for (auto* format : m_formatManager.getFormats())
    {
        juce::PluginDirectoryScanner scanner(
            m_pluginList,
            *format,
            directory,
            recursive,
            juce::File()
        );
        
        juce::PluginDescription desc;
        while (scanner.scanNextFile(true, desc))
        {
            foundPlugins.add(new juce::PluginDescription(desc));
        }
    }
    
    DBG("Scanned " << foundPlugins.size() << " plugins in " << directory.getFullPathName());
    return foundPlugins.size() > 0;
}

void PluginManager::clearPluginList()
{
    m_pluginList.clear();
}

void PluginManager::savePluginList()
{
    juce::File pluginListFile = juce::File::getSpecialLocation(
        juce::File::userApplicationDataDirectory
    ).getChildFile("MusicStudio").getChildFile("plugins.xml");
    
    if (!pluginListFile.getParentDirectory().exists())
        pluginListFile.getParentDirectory().createDirectory();
    
    auto xml = m_pluginList.createXml();
    if (xml)
    {
        xml->writeTo(pluginListFile);
    }
}

void PluginManager::loadPluginList()
{
    juce::File pluginListFile = juce::File::getSpecialLocation(
        juce::File::userApplicationDataDirectory
    ).getChildFile("MusicStudio").getChildFile("plugins.xml");
    
    if (pluginListFile.existsAsFile())
    {
        auto xml = juce::XmlDocument::parse(pluginListFile);
        if (xml)
        {
            m_pluginList.recreateFromXml(*xml);
        }
    }
}

}
