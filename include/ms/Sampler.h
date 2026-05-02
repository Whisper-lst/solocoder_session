#pragma once

#include "ms/Core.h"
#include <juce_audio_formats/juce_audio_formats.h>
#include <juce_audio_basics/juce_audio_basics.h>
#include <vector>
#include <memory>
#include <unordered_map>

namespace ms {

class Sampler : public juce::AudioProcessor,
                 public juce::ChangeBroadcaster
{
public:
    struct Sample {
        juce::String name;
        juce::File file;
        std::unique_ptr<juce::AudioBuffer<float>> audioData;
        int sampleRate;
        int numChannels;
        int numSamples;
        double duration;
        
        int rootNote = 60;
        int noteLow = 0;
        int noteHigh = 127;
        int velocityLow = 0;
        int velocityHigh = 127;
        
        double attack = 0.0;
        double decay = 0.0;
        double sustain = 1.0;
        double release = 0.1;
    };
    
    struct Voice {
        int id;
        int note;
        int velocity;
        double position;
        double gain;
        bool active;
        int sampleIndex;
        
        double envelopePhase;
        double envelopeLevel;
    };
    
    Sampler();
    ~Sampler() override;
    
    int getNumSamples() const { return static_cast<int>(m_samples.size()); }
    std::shared_ptr<Sample> getSample(int index) const;
    std::shared_ptr<Sample> getSample(const juce::String& name) const;
    
    int addSample(std::shared_ptr<Sample> sample);
    void removeSample(int index);
    void clearSamples();
    
    bool loadSample(const juce::File& file, int rootNote = 60);
    
    void setSampleRootNote(int index, int rootNote);
    void setSampleRange(int index, int noteLow, int noteHigh,
                        int velocityLow, int velocityHigh);
    void setSampleADSR(int index, double attack, double decay,
                       double sustain, double release);
    
    void noteOn(int note, int velocity);
    void noteOff(int note, int velocity);
    void allNotesOff();
    
    void prepareToPlay(double sampleRate, int samplesPerBlock) override;
    void releaseResources() override;
    void processBlock(juce::AudioBuffer<float>& buffer,
                       juce::MidiBuffer& midiMessages) override;
    
    bool hasEditor() const override { return false; }
    juce::AudioProcessorEditor* createEditor() override { return nullptr; }
    
    const juce::String getName() const override { return "Sampler"; }
    bool acceptsMidi() const override { return true; }
    bool producesMidi() const override { return false; }
    double getTailLengthSeconds() const override { return 0.0; }
    
    int getNumPrograms() override { return 1; }
    int getCurrentProgram() override { return 0; }
    void setCurrentProgram(int index) override {}
    const juce::String getProgramName(int index) override { return {}; }
    void changeProgramName(int index, const juce::String& newName) override {}
    
    void getStateInformation(juce::MemoryBlock& destData) override;
    void setStateInformation(const void* data, int sizeInBytes) override;
    
private:
    std::vector<std::shared_ptr<Sample>> m_samples;
    std::vector<Voice> m_voices;
    
    juce::AudioFormatManager m_formatManager;
    
    double m_sampleRate = DEFAULT_SAMPLE_RATE;
    int m_blockSize = DEFAULT_BLOCK_SIZE;
    int m_numVoices = 8;
    
    JUCE_DECLARE_NON_COPYABLE_WITH_LEAK_DETECTOR(Sampler)
};

}
