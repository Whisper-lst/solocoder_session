#include "ms/Sampler.h"
#include <juce_core/juce_core.h>

namespace ms {

Sampler::Sampler()
{
    m_formatManager.registerBasicFormats();
    
    m_voices.reserve(m_numVoices);
    for (int i = 0; i < m_numVoices; ++i)
    {
        m_voices.push_back({i, 0, 0, 0.0, 0.0, false, -1, 0.0, 0.0});
    }
}

Sampler::~Sampler()
{
    m_samples.clear();
}

std::shared_ptr<Sampler::Sample> Sampler::getSample(int index) const
{
    if (index < 0 || index >= static_cast<int>(m_samples.size()))
        return nullptr;
    return m_samples[index];
}

std::shared_ptr<Sampler::Sample> Sampler::getSample(const juce::String& name) const
{
    for (const auto& sample : m_samples)
    {
        if (sample->name == name)
            return sample;
    }
    return nullptr;
}

int Sampler::addSample(std::shared_ptr<Sample> sample)
{
    if (!sample)
        return -1;
    
    m_samples.push_back(sample);
    sendChangeMessage();
    return static_cast<int>(m_samples.size()) - 1;
}

void Sampler::removeSample(int index)
{
    if (index < 0 || index >= static_cast<int>(m_samples.size()))
        return;
    
    m_samples.erase(m_samples.begin() + index);
    sendChangeMessage();
}

void Sampler::clearSamples()
{
    m_samples.clear();
    sendChangeMessage();
}

bool Sampler::loadSample(const juce::File& file, int rootNote)
{
    if (!file.existsAsFile())
        return false;
    
    std::unique_ptr<juce::AudioFormatReader> reader(
        m_formatManager.createReaderFor(file)
    );
    
    if (!reader)
        return false;
    
    auto sample = std::make_shared<Sample>();
    sample->name = file.getFileNameWithoutExtension();
    sample->file = file;
    sample->sampleRate = static_cast<int>(reader->sampleRate);
    sample->numChannels = static_cast<int>(reader->numChannels);
    sample->numSamples = static_cast<int>(reader->lengthInSamples);
    sample->duration = reader->lengthInSamples / reader->sampleRate;
    sample->rootNote = rootNote;
    sample->noteLow = 0;
    sample->noteHigh = 127;
    sample->velocityLow = 0;
    sample->velocityHigh = 127;
    
    sample->audioData = std::make_unique<juce::AudioBuffer<float>>(
        sample->numChannels,
        sample->numSamples
    );
    
    reader->read(sample->audioData.get(), 0, sample->numSamples, 0, true, true);
    
    m_samples.push_back(sample);
    sendChangeMessage();
    
    DBG("Loaded sample: " << sample->name << " (" << sample->duration << "s)");
    return true;
}

void Sampler::setSampleRootNote(int index, int rootNote)
{
    if (index < 0 || index >= static_cast<int>(m_samples.size()))
        return;
    
    m_samples[index]->rootNote = juce::jlimit(0, 127, rootNote);
    sendChangeMessage();
}

void Sampler::setSampleRange(int index, int noteLow, int noteHigh,
                              int velocityLow, int velocityHigh)
{
    if (index < 0 || index >= static_cast<int>(m_samples.size()))
        return;
    
    m_samples[index]->noteLow = juce::jlimit(0, 127, noteLow);
    m_samples[index]->noteHigh = juce::jlimit(0, 127, noteHigh);
    m_samples[index]->velocityLow = juce::jlimit(0, 127, velocityLow);
    m_samples[index]->velocityHigh = juce::jlimit(0, 127, velocityHigh);
    sendChangeMessage();
}

void Sampler::setSampleADSR(int index, double attack, double decay,
                             double sustain, double release)
{
    if (index < 0 || index >= static_cast<int>(m_samples.size()))
        return;
    
    m_samples[index]->attack = juce::jlimit(0.0, 10.0, attack);
    m_samples[index]->decay = juce::jlimit(0.0, 10.0, decay);
    m_samples[index]->sustain = juce::jlimit(0.0, 1.0, sustain);
    m_samples[index]->release = juce::jlimit(0.0, 10.0, release);
    sendChangeMessage();
}

void Sampler::noteOn(int note, int velocity)
{
    if (m_samples.empty())
        return;
    
    int sampleIndex = -1;
    for (int i = 0; i < static_cast<int>(m_samples.size()); ++i)
    {
        const auto& sample = m_samples[i];
        if (note >= sample->noteLow && note <= sample->noteHigh &&
            velocity >= sample->velocityLow && velocity <= sample->velocityHigh)
        {
            sampleIndex = i;
            break;
        }
    }
    
    if (sampleIndex < 0)
        sampleIndex = 0;
    
    for (auto& voice : m_voices)
    {
        if (!voice.active)
        {
            voice.note = note;
            voice.velocity = velocity;
            voice.position = 0.0;
            voice.gain = static_cast<double>(velocity) / 127.0;
            voice.active = true;
            voice.sampleIndex = sampleIndex;
            voice.envelopePhase = 0.0;
            voice.envelopeLevel = 0.0;
            return;
        }
    }
}

void Sampler::noteOff(int note, int /*velocity*/)
{
    for (auto& voice : m_voices)
    {
        if (voice.active && voice.note == note)
        {
            const auto& sample = m_samples[voice.sampleIndex];
            if (sample->release > 0)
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

void Sampler::allNotesOff()
{
    for (auto& voice : m_voices)
    {
        voice.active = false;
    }
}

void Sampler::prepareToPlay(double sampleRate, int samplesPerBlock)
{
    m_sampleRate = sampleRate;
    m_blockSize = samplesPerBlock;
}

void Sampler::releaseResources()
{
}

void Sampler::processBlock(juce::AudioBuffer<float>& buffer,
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
                
                const auto& sample = m_samples[voice.sampleIndex];
                int startSample = static_cast<int>(voice.position);
                int endSample = startSample + (sampleNum - samplePosition);
                
                double playbackRate = std::pow(2.0, (voice.note - sample->rootNote) / 12.0);
                
                for (int ch = 0; ch < buffer.getNumChannels(); ++ch)
                {
                    float* dest = buffer.getWritePointer(ch) + samplePosition;
                    const float* src = sample->audioData->getReadPointer(ch % sample->numChannels);
                    
                    double pos = voice.position;
                    for (int i = 0; i < sampleNum - samplePosition; ++i)
                    {
                        int srcIdx = static_cast<int>(pos);
                        if (srcIdx >= sample->numSamples - 1)
                        {
                            dest[i] = 0.0f;
                        }
                        else
                        {
                            double frac = pos - srcIdx;
                            dest[i] += static_cast<float>(
                                (src[srcIdx] * (1.0 - frac) + src[srcIdx + 1] * frac) *
                                voice.gain * voice.envelopeLevel
                            );
                        }
                        pos += playbackRate;
                    }
                }
                
                voice.position += static_cast<double>(sampleNum - samplePosition) * playbackRate;
                
                if (static_cast<int>(voice.position) >= sample->numSamples)
                {
                    voice.active = false;
                }
            }
            
            samplePosition = sampleNum;
        }
        
        const auto message = metadata.getMessage();
        
        if (message.isNoteOn())
        {
            noteOn(message.getNoteNumber(), message.getVelocity());
        }
        else if (message.isNoteOff())
        {
            noteOff(message.getNoteNumber(), message.getVelocity());
        }
    }
    
    if (samplePosition < buffer.getNumSamples())
    {
        for (auto& voice : m_voices)
        {
            if (!voice.active)
                continue;
            
            const auto& sample = m_samples[voice.sampleIndex];
            
            double playbackRate = std::pow(2.0, (voice.note - sample->rootNote) / 12.0);
            const double sampleIncrement = playbackRate / m_sampleRate;
            
            const double attackLength = sample->attack * m_sampleRate;
            const double decayLength = sample->decay * m_sampleRate;
            const double releaseLength = sample->release * m_sampleRate;
            
            for (int ch = 0; ch < buffer.getNumChannels(); ++ch)
            {
                float* dest = buffer.getWritePointer(ch) + samplePosition;
                const float* src = sample->audioData->getReadPointer(ch % sample->numChannels);
                
                double pos = voice.position;
                double envPhase = voice.envelopePhase;
                double envLevel = voice.envelopeLevel;
                
                for (int i = 0; i < buffer.getNumSamples() - samplePosition; ++i)
                {
                    int srcIdx = static_cast<int>(pos);
                    if (srcIdx >= sample->numSamples - 1)
                    {
                        dest[i] = 0.0f;
                    }
                    else
                    {
                        if (envPhase == 0.0)
                        {
                            envLevel = std::min(1.0, envLevel + 1.0 / attackLength);
                            if (envLevel >= 1.0)
                                envPhase = 1.0;
                        }
                        else if (envPhase == 1.0)
                        {
                            envLevel = std::max(sample->sustain, envLevel - (1.0 - sample->sustain) / decayLength);
                            if (envLevel <= sample->sustain)
                                envPhase = 2.0;
                        }
                        else if (envPhase == 3.0)
                        {
                            envLevel = std::max(0.0, envLevel - sample->sustain / releaseLength);
                            if (envLevel <= 0.0)
                            {
                                voice.active = false;
                                break;
                            }
                        }
                        
                        double frac = pos - srcIdx;
                        dest[i] += static_cast<float>(
                            (src[srcIdx] * (1.0 - frac) + src[srcIdx + 1] * frac) *
                            voice.gain * envLevel
                        );
                    }
                    pos += playbackRate;
                }
                
                if (voice.active)
                {
                    voice.envelopePhase = envPhase;
                    voice.envelopeLevel = envLevel;
                }
            }
            
            voice.position += static_cast<double>(buffer.getNumSamples() - samplePosition) * playbackRate;
            
            if (static_cast<int>(voice.position) >= sample->numSamples)
            {
                voice.active = false;
            }
        }
    }
    
    midiMessages.clear();
}

void Sampler::getStateInformation(juce::MemoryBlock& destData)
{
    juce::ValueTree state("Sampler");
    state.setProperty("numSamples", static_cast<int>(m_samples.size()), nullptr);
    state.setProperty("numVoices", m_numVoices, nullptr);
    
    juce::MemoryOutputStream stream(destData, false);
    state.writeToStream(stream);
}

void Sampler::setStateInformation(const void* data, int sizeInBytes)
{
    if (auto tree = juce::ValueTree::readFromData(data, static_cast<size_t>(sizeInBytes)))
    {
        if (tree.hasType("Sampler"))
        {
            m_numVoices = static_cast<int>(tree.getProperty("numVoices", m_numVoices));
            sendChangeMessage();
        }
    }
}

}
