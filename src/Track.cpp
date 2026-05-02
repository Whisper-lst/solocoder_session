#include "ms/Track.h"
#include <juce_core/juce_core.h>
#include <cmath>

namespace ms {

Track::Track(TrackType type, const juce::String& name)
    : m_type(type),
      m_name(name)
{
}

Track::~Track()
{
    m_plugins.clear();
}

void Track::setType(TrackType type)
{
    if (m_type == type)
        return;
    m_type = type;
    sendChangeMessage();
}

void Track::setName(const juce::String& name)
{
    if (m_name == name)
        return;
    m_name = name;
    sendChangeMessage();
}

void Track::setVolume(double volume)
{
    m_volume = juce::jlimit(0.0, 2.0, volume);
    sendChangeMessage();
}

void Track::setPan(double pan)
{
    m_pan = juce::jlimit(-1.0, 1.0, pan);
    sendChangeMessage();
}

void Track::setMuted(bool muted)
{
    if (m_muted == muted)
        return;
    m_muted = muted;
    sendChangeMessage();
}

void Track::setSolo(bool solo)
{
    if (m_solo == solo)
        return;
    m_solo = solo;
    sendChangeMessage();
}

std::shared_ptr<juce::AudioProcessor> Track::getPlugin(int index) const
{
    if (index < 0 || index >= static_cast<int>(m_plugins.size()))
        return nullptr;
    return m_plugins[index];
}

void Track::addPlugin(std::shared_ptr<juce::AudioProcessor> plugin)
{
    if (!plugin)
        return;
    
    m_plugins.push_back(plugin);
    plugin->addListener(this);
    sendChangeMessage();
}

void Track::insertPlugin(int index, std::shared_ptr<juce::AudioProcessor> plugin)
{
    if (!plugin || index < 0 || index > static_cast<int>(m_plugins.size()))
        return;
    
    m_plugins.insert(m_plugins.begin() + index, plugin);
    plugin->addListener(this);
    sendChangeMessage();
}

void Track::removePlugin(int index)
{
    if (index < 0 || index >= static_cast<int>(m_plugins.size()))
        return;
    
    auto plugin = m_plugins[index];
    plugin->removeListener(this);
    m_plugins.erase(m_plugins.begin() + index);
    sendChangeMessage();
}

void Track::movePlugin(int fromIndex, int toIndex)
{
    if (fromIndex < 0 || fromIndex >= static_cast<int>(m_plugins.size()))
        return;
    if (toIndex < 0 || toIndex >= static_cast<int>(m_plugins.size()))
        return;
    if (fromIndex == toIndex)
        return;
    
    auto plugin = m_plugins[fromIndex];
    m_plugins.erase(m_plugins.begin() + fromIndex);
    m_plugins.insert(m_plugins.begin() + (toIndex < fromIndex ? toIndex : toIndex - 1), plugin);
    sendChangeMessage();
}

void Track::prepareToPlay(double sampleRate, int samplesPerBlock)
{
    for (auto& plugin : m_plugins)
    {
        plugin->prepareToPlay(sampleRate, samplesPerBlock);
    }
    
    sendChangeMessage();
}

void Track::releaseResources()
{
    for (auto& plugin : m_plugins)
    {
        plugin->releaseResources();
    }
    
    sendChangeMessage();
}

void Track::processBlock(juce::AudioBuffer<float>& buffer,
                          juce::MidiBuffer& midiMessages)
{
    if (m_muted)
    {
        buffer.clear();
        midiMessages.clear();
        return;
    }
    
    for (auto& plugin : m_plugins)
    {
        plugin->processBlock(buffer, midiMessages);
    }
    
    const double panNormalized = (m_pan + 1.0) * 0.25;
    const double panAngle = panNormalized * juce::MathConstants<double>::halfPi;
    
    const double leftGain = std::cos(panAngle) * m_volume;
    const double rightGain = std::sin(panAngle) * m_volume;
    
    if (buffer.getNumChannels() >= 1)
    {
        buffer.applyGain(0, 0, buffer.getNumSamples(), static_cast<float>(leftGain));
    }
    
    if (buffer.getNumChannels() >= 2)
    {
        buffer.applyGain(1, 0, buffer.getNumSamples(), static_cast<float>(rightGain));
    }
}

void Track::getStateInformation(juce::MemoryBlock& destData)
{
    juce::ValueTree state("Track");
    state.setProperty("name", m_name, nullptr);
    state.setProperty("type", static_cast<int>(m_type), nullptr);
    state.setProperty("volume", m_volume, nullptr);
    state.setProperty("pan", m_pan, nullptr);
    state.setProperty("muted", m_muted, nullptr);
    state.setProperty("solo", m_solo, nullptr);
    
    juce::MemoryOutputStream stream(destData, false);
    state.writeToStream(stream);
}

void Track::setStateInformation(const void* data, int sizeInBytes)
{
    if (auto tree = juce::ValueTree::readFromData(data, static_cast<size_t>(sizeInBytes)))
    {
        if (tree.hasType("Track"))
        {
            m_name = tree.getProperty("name", m_name).toString();
            m_type = static_cast<TrackType>(static_cast<int>(tree.getProperty("type", static_cast<int>(m_type))));
            m_volume = static_cast<double>(tree.getProperty("volume", m_volume));
            m_pan = static_cast<double>(tree.getProperty("pan", m_pan));
            m_muted = static_cast<bool>(tree.getProperty("muted", m_muted));
            m_solo = static_cast<bool>(tree.getProperty("solo", m_solo));
            
            sendChangeMessage();
        }
    }
}

void Track::audioProcessorChanged(juce::AudioProcessor* /*processor*/,
                                    const juce::AudioProcessor::ChangeDetails& /*details*/)
{
    sendChangeMessage();
}

}
