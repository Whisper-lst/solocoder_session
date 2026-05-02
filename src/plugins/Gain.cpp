#include "ms/plugins/Gain.h"

namespace ms {
namespace plugins {

Gain::Gain()
{
}

Gain::~Gain()
{
}

void Gain::prepareToPlay(double /*sampleRate*/, int /*samplesPerBlock*/)
{
}

void Gain::releaseResources()
{
}

void Gain::processBlock(juce::AudioBuffer<float>& buffer,
                         juce::MidiBuffer& /*midiMessages*/)
{
    if (m_muted)
    {
        buffer.clear();
        return;
    }
    
    if (m_gain != 1.0f)
    {
        buffer.applyGain(m_gain);
    }
}

void Gain::getStateInformation(juce::MemoryBlock& destData)
{
    juce::ValueTree state("Gain");
    state.setProperty("gain", m_gain, nullptr);
    state.setProperty("muted", m_muted, nullptr);
    
    juce::MemoryOutputStream stream(destData, false);
    state.writeToStream(stream);
}

void Gain::setStateInformation(const void* data, int sizeInBytes)
{
    if (auto tree = juce::ValueTree::readFromData(data, static_cast<size_t>(sizeInBytes)))
    {
        if (tree.hasType("Gain"))
        {
            m_gain = static_cast<float>(tree.getProperty("gain", m_gain));
            m_muted = static_cast<bool>(tree.getProperty("muted", m_muted));
        }
    }
}

void Gain::setGain(float gain)
{
    m_gain = juce::jlimit(0.0f, 2.0f, gain);
}

void Gain::setMuted(bool muted)
{
    m_muted = muted;
}

}
}
