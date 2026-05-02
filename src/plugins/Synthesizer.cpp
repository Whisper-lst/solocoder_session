#include "ms/plugins/Synthesizer.h"
#include <juce_core/juce_core.h>
#include <cmath>

namespace ms {
namespace plugins {

Synthesizer::Synthesizer()
{
    m_voices.reserve(MAX_VOICES);
    for (int i = 0; i < MAX_VOICES; ++i)
    {
        m_voices.push_back({0, 0, 0.0, 0.0, 0.0, false, 0.0, 0.0});
    }
}

Synthesizer::~Synthesizer()
{
}

void Synthesizer::prepareToPlay(double sampleRate, int samplesPerBlock)
{
    m_sampleRate = sampleRate;
    m_blockSize = samplesPerBlock;
}

void Synthesizer::releaseResources()
{
}

double Synthesizer::noteToFrequency(int note)
{
    return 440.0 * std::pow(2.0, (note - 69) / 12.0);
}

double Synthesizer::generateSample(double phase, double /*frequency*/)
{
    double sample = 0.0;
    
    switch (m_waveform)
    {
        case Sine:
            sample = std::sin(phase * 2.0 * juce::MathConstants<double>::pi);
            break;
            
        case Square:
            sample = (phase - std::floor(phase)) < 0.5 ? 1.0 : -1.0;
            break;
            
        case Sawtooth:
            sample = 2.0 * (phase - std::floor(phase)) - 1.0;
            break;
            
        case Triangle:
        {
            double t = phase - std::floor(phase);
            sample = (t < 0.5) ? (4.0 * t - 1.0) : (3.0 - 4.0 * t);
            break;
        }
            
        case Noise:
            sample = (std::rand() / static_cast<double>(RAND_MAX)) * 2.0 - 1.0;
            break;
    }
    
    return sample;
}

void Synthesizer::processBlock(juce::AudioBuffer<float>& buffer,
                                juce::MidiBuffer& midiMessages)
{
    buffer.clear();
    
    int samplePosition = 0;
    
    for (const auto metadata : midiMessages)
    {
        const auto sampleNum = metadata.samplePosition;
        
        if (sampleNum > samplePosition)
        {
            for (auto& voice : m_voices)
            {
                if (!voice.active)
                    continue;
                
                const double attackLength = m_attack * m_sampleRate;
                const double decayLength = m_decay * m_sampleRate;
                const double releaseLength = m_release * m_sampleRate;
                
                const double phaseIncrement = voice.frequency / m_sampleRate;
                
                for (int ch = 0; ch < buffer.getNumChannels(); ++ch)
                {
                    float* dest = buffer.getWritePointer(ch) + samplePosition;
                    
                    double phase = voice.phase;
                    double envPhase = voice.envelopePhase;
                    double envLevel = voice.envelopeLevel;
                    
                    for (int i = 0; i < sampleNum - samplePosition; ++i)
                    {
                        if (envPhase == 0.0)
                        {
                            envLevel = std::min(1.0, envLevel + 1.0 / attackLength);
                            if (envLevel >= 1.0)
                                envPhase = 1.0;
                        }
                        else if (envPhase == 1.0)
                        {
                            envLevel = std::max(static_cast<double>(m_sustain), 
                                envLevel - (1.0 - static_cast<double>(m_sustain)) / decayLength);
                            if (envLevel <= static_cast<double>(m_sustain))
                                envPhase = 2.0;
                        }
                        else if (envPhase == 3.0)
                        {
                            envLevel = std::max(0.0, envLevel - static_cast<double>(m_sustain) / releaseLength);
                            if (envLevel <= 0.0)
                            {
                                voice.active = false;
                                break;
                            }
                        }
                        
                        dest[i] += static_cast<float>(
                            generateSample(phase, voice.frequency) * 
                            voice.gain * envLevel * m_gain
                        );
                        
                        phase += phaseIncrement;
                        phase -= std::floor(phase);
                    }
                    
                    if (voice.active)
                    {
                        voice.envelopePhase = envPhase;
                        voice.envelopeLevel = envLevel;
                    }
                }
                
                if (voice.active)
                {
                    voice.phase += (sampleNum - samplePosition) * phaseIncrement;
                    voice.phase -= std::floor(voice.phase);
                }
            }
            
            samplePosition = sampleNum;
        }
        
        const auto message = metadata.getMessage();
        
        if (message.isNoteOn() && message.getVelocity() > 0)
        {
            for (auto& voice : m_voices)
            {
                if (!voice.active)
                {
                    voice.note = message.getNoteNumber();
                    voice.velocity = message.getVelocity();
                    voice.frequency = noteToFrequency(voice.note);
                    voice.phase = 0.0;
                    voice.gain = static_cast<double>(voice.velocity) / 127.0;
                    voice.active = true;
                    voice.envelopePhase = 0.0;
                    voice.envelopeLevel = 0.0;
                    break;
                }
            }
        }
        else if (message.isNoteOff() || 
                 (message.isNoteOn() && message.getVelocity() == 0))
        {
            for (auto& voice : m_voices)
            {
                if (voice.active && voice.note == message.getNoteNumber())
                {
                    if (m_release > 0)
                    {
                        voice.envelopePhase = 3.0;
                    }
                    else
                    {
                        voice.active = false;
                    }
                }
            }
        }
    }
    
    if (samplePosition < buffer.getNumSamples())
    {
        for (auto& voice : m_voices)
        {
            if (!voice.active)
                continue;
            
            const double attackLength = m_attack * m_sampleRate;
            const double decayLength = m_decay * m_sampleRate;
            const double releaseLength = m_release * m_sampleRate;
            
            const double phaseIncrement = voice.frequency / m_sampleRate;
            
            for (int ch = 0; ch < buffer.getNumChannels(); ++ch)
            {
                float* dest = buffer.getWritePointer(ch) + samplePosition;
                
                double phase = voice.phase;
                double envPhase = voice.envelopePhase;
                double envLevel = voice.envelopeLevel;
                
                for (int i = 0; i < buffer.getNumSamples() - samplePosition; ++i)
                {
                    if (envPhase == 0.0)
                    {
                        envLevel = std::min(1.0, envLevel + 1.0 / attackLength);
                        if (envLevel >= 1.0)
                            envPhase = 1.0;
                    }
                    else if (envPhase == 1.0)
                    {
                        envLevel = std::max(static_cast<double>(m_sustain), 
                            envLevel - (1.0 - static_cast<double>(m_sustain)) / decayLength);
                        if (envLevel <= static_cast<double>(m_sustain))
                            envPhase = 2.0;
                    }
                    else if (envPhase == 3.0)
                    {
                        envLevel = std::max(0.0, envLevel - static_cast<double>(m_sustain) / releaseLength);
                        if (envLevel <= 0.0)
                        {
                            voice.active = false;
                            break;
                        }
                    }
                    
                    dest[i] += static_cast<float>(
                        generateSample(phase, voice.frequency) * 
                        voice.gain * envLevel * m_gain
                    );
                    
                    phase += phaseIncrement;
                    phase -= std::floor(phase);
                }
                
                if (voice.active)
                {
                    voice.envelopePhase = envPhase;
                    voice.envelopeLevel = envLevel;
                }
            }
            
            if (voice.active)
            {
                voice.phase += (buffer.getNumSamples() - samplePosition) * phaseIncrement;
                voice.phase -= std::floor(voice.phase);
            }
        }
    }
    
    midiMessages.clear();
}

void Synthesizer::getStateInformation(juce::MemoryBlock& destData)
{
    juce::ValueTree state("Synthesizer");
    state.setProperty("waveform", static_cast<int>(m_waveform), nullptr);
    state.setProperty("gain", m_gain, nullptr);
    state.setProperty("attack", m_attack, nullptr);
    state.setProperty("decay", m_decay, nullptr);
    state.setProperty("sustain", m_sustain, nullptr);
    state.setProperty("release", m_release, nullptr);
    
    juce::MemoryOutputStream stream(destData, false);
    state.writeToStream(stream);
}

void Synthesizer::setStateInformation(const void* data, int sizeInBytes)
{
    if (auto tree = juce::ValueTree::readFromData(data, static_cast<size_t>(sizeInBytes)))
    {
        if (tree.hasType("Synthesizer"))
        {
            m_waveform = static_cast<WaveformType>(static_cast<int>(tree.getProperty("waveform", static_cast<int>(m_waveform))));
            m_gain = static_cast<float>(tree.getProperty("gain", m_gain));
            m_attack = static_cast<float>(tree.getProperty("attack", m_attack));
            m_decay = static_cast<float>(tree.getProperty("decay", m_decay));
            m_sustain = static_cast<float>(tree.getProperty("sustain", m_sustain));
            m_release = static_cast<float>(tree.getProperty("release", m_release));
        }
    }
}

void Synthesizer::setWaveform(WaveformType type)
{
    m_waveform = type;
}

void Synthesizer::setGain(float gain)
{
    m_gain = juce::jlimit(0.0f, 1.0f, gain);
}

void Synthesizer::setAttack(float attack)
{
    m_attack = juce::jlimit(0.001f, 10.0f, attack);
}

void Synthesizer::setDecay(float decay)
{
    m_decay = juce::jlimit(0.001f, 10.0f, decay);
}

void Synthesizer::setSustain(float sustain)
{
    m_sustain = juce::jlimit(0.0f, 1.0f, sustain);
}

void Synthesizer::setRelease(float release)
{
    m_release = juce::jlimit(0.001f, 10.0f, release);
}

}
}
