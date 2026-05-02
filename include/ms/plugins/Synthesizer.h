#pragma once

#include "ms/Core.h"
#include <juce_audio_processors/juce_audio_processors.h>
#include <juce_dsp/juce_dsp.h>

namespace ms {
namespace plugins {

class Synthesizer : public juce::AudioProcessor
{
public:
    enum WaveformType {
        Sine,
        Square,
        Sawtooth,
        Triangle,
        Noise
    };
    
    Synthesizer();
    ~Synthesizer() override;
    
    void prepareToPlay(double sampleRate, int samplesPerBlock) override;
    void releaseResources() override;
    void processBlock(juce::AudioBuffer<float>& buffer,
                       juce::MidiBuffer& midiMessages) override;
    
    bool hasEditor() const override { return false; }
    juce::AudioProcessorEditor* createEditor() override { return nullptr; }
    
    const juce::String getName() const override { return "Synth"; }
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
    
    void setWaveform(WaveformType type);
    void setGain(float gain);
    void setAttack(float attack);
    void setDecay(float decay);
    void setSustain(float sustain);
    void setRelease(float release);
    
private:
    struct Voice {
        int note;
        int velocity;
        double phase;
        double frequency;
        double gain;
        bool active;
        
        double envelopePhase;
        double envelopeLevel;
    };
    
    WaveformType m_waveform = Sawtooth;
    float m_gain = 0.5f;
    float m_attack = 0.01f;
    float m_decay = 0.1f;
    float m_sustain = 0.7f;
    float m_release = 0.3f;
    
    double m_sampleRate = DEFAULT_SAMPLE_RATE;
    int m_blockSize = DEFAULT_BLOCK_SIZE;
    
    std::vector<Voice> m_voices;
    static const int MAX_VOICES = 8;
    
    double noteToFrequency(int note);
    double generateSample(double phase, double frequency);
    
    JUCE_DECLARE_NON_COPYABLE_WITH_LEAK_DETECTOR(Synthesizer)
};

}
}
