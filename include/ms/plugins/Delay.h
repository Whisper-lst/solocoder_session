#pragma once

#include "ms/Core.h"
#include <juce_audio_processors/juce_audio_processors.h>
#include <juce_dsp/juce_dsp.h>

namespace ms {
namespace plugins {

class Delay : public juce::AudioProcessor
{
public:
    Delay();
    ~Delay() override;
    
    void prepareToPlay(double sampleRate, int samplesPerBlock) override;
    void releaseResources() override;
    void processBlock(juce::AudioBuffer<float>& buffer,
                       juce::MidiBuffer& midiMessages) override;
    
    bool hasEditor() const override { return false; }
    juce::AudioProcessorEditor* createEditor() override { return nullptr; }
    
    const juce::String getName() const override { return "Delay"; }
    bool acceptsMidi() const override { return false; }
    bool producesMidi() const override { return false; }
    double getTailLengthSeconds() const override { return 2.0; }
    
    int getNumPrograms() override { return 1; }
    int getCurrentProgram() override { return 0; }
    void setCurrentProgram(int index) override {}
    const juce::String getProgramName(int index) override { return {}; }
    void changeProgramName(int index, const juce::String& newName) override {}
    
    void getStateInformation(juce::MemoryBlock& destData) override;
    void setStateInformation(const void* data, int sizeInBytes) override;
    
    void setDelayTime(float seconds);
    float getDelayTime() const { return m_delayTime; }
    
    void setFeedback(float feedback);
    float getFeedback() const { return m_feedback; }
    
    void setMix(float mix);
    float getMix() const { return m_mix; }
    
private:
    float m_delayTime = 0.3f;
    float m_feedback = 0.5f;
    float m_mix = 0.5f;
    
    double m_sampleRate = DEFAULT_SAMPLE_RATE;
    int m_blockSize = DEFAULT_BLOCK_SIZE;
    
    juce::AudioBuffer<float> m_delayBuffer;
    int m_delayBufferSize = 0;
    int m_writePosition = 0;
    
    void updateDelayBuffer();
    
    JUCE_DECLARE_NON_COPYABLE_WITH_LEAK_DETECTOR(Delay)
};

}
}
