#include "ms/plugins/Delay.h"
#include <cmath>

namespace ms {
namespace plugins {

Delay::Delay()
{
}

Delay::~Delay()
{
}

void Delay::prepareToPlay(double sampleRate, int samplesPerBlock)
{
    m_sampleRate = sampleRate;
    m_blockSize = samplesPerBlock;
    updateDelayBuffer();
}

void Delay::releaseResources()
{
    m_delayBuffer.clear();
}

void Delay::updateDelayBuffer()
{
    const int maxDelaySamples = static_cast<int>(2.0 * m_sampleRate);
    if (m_delayBufferSize != maxDelaySamples)
    {
        m_delayBuffer.setSize(2, maxDelaySamples);
        m_delayBuffer.clear();
        m_delayBufferSize = maxDelaySamples;
        m_writePosition = 0;
    }
}

void Delay::processBlock(juce::AudioBuffer<float>& buffer,
                          juce::MidiBuffer& /*midiMessages*/)
{
    const int numSamples = buffer.getNumSamples();
    const int numChannels = buffer.getNumChannels();
    
    const int delaySamples = static_cast<int>(m_delayTime * m_sampleRate);
    
    for (int i = 0; i < numSamples; ++i)
    {
        const int readPosition = (m_writePosition - delaySamples + m_delayBufferSize) % m_delayBufferSize;
        
        for (int ch = 0; ch < numChannels && ch < 2; ++ch)
        {
            const float dry = buffer.getSample(ch, i);
            const float delayed = m_delayBuffer.getSample(ch, readPosition);
            
            const float wet = dry + delayed * m_feedback;
            const float output = dry * (1.0f - m_mix) + wet * m_mix;
            
            buffer.setSample(ch, i, output);
            m_delayBuffer.setSample(ch, m_writePosition, wet);
        }
        
        m_writePosition = (m_writePosition + 1) % m_delayBufferSize;
    }
}

void Delay::getStateInformation(juce::MemoryBlock& destData)
{
    juce::ValueTree state("Delay");
    state.setProperty("delayTime", m_delayTime, nullptr);
    state.setProperty("feedback", m_feedback, nullptr);
    state.setProperty("mix", m_mix, nullptr);
    
    juce::MemoryOutputStream stream(destData, false);
    state.writeToStream(stream);
}

void Delay::setStateInformation(const void* data, int sizeInBytes)
{
    if (auto tree = juce::ValueTree::readFromData(data, static_cast<size_t>(sizeInBytes)))
    {
        if (tree.hasType("Delay"))
        {
            m_delayTime = static_cast<float>(tree.getProperty("delayTime", m_delayTime));
            m_feedback = static_cast<float>(tree.getProperty("feedback", m_feedback));
            m_mix = static_cast<float>(tree.getProperty("mix", m_mix));
        }
    }
}

void Delay::setDelayTime(float seconds)
{
    m_delayTime = juce::jlimit(0.01f, 2.0f, seconds);
}

void Delay::setFeedback(float feedback)
{
    m_feedback = juce::jlimit(0.0f, 0.99f, feedback);
}

void Delay::setMix(float mix)
{
    m_mix = juce::jlimit(0.0f, 1.0f, mix);
}

}
}
