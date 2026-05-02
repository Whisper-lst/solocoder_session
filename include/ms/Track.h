#pragma once

#include "ms/Core.h"
#include <juce_audio_processors/juce_audio_processors.h>
#include <vector>
#include <memory>
#include <string>

namespace ms {

class Track : public juce::AudioProcessor,
               public juce::AudioProcessorListener,
               public juce::ChangeBroadcaster
{
public:
    enum class TrackType {
        Audio,
        Instrument,
        Bus,
        Master
    };
    
    Track(TrackType type = TrackType::Audio, const juce::String& name = "Track");
    ~Track() override;
    
    TrackType getType() const { return m_type; }
    void setType(TrackType type);
    
    juce::String getName() const { return m_name; }
    void setName(const juce::String& name);
    
    double getVolume() const { return m_volume; }
    void setVolume(double volume);
    
    double getPan() const { return m_pan; }
    void setPan(double pan);
    
    bool isMuted() const { return m_muted; }
    void setMuted(bool muted);
    
    bool isSolo() const { return m_solo; }
    void setSolo(bool solo);
    
    int getNumPlugins() const { return static_cast<int>(m_plugins.size()); }
    std::shared_ptr<juce::AudioProcessor> getPlugin(int index) const;
    void addPlugin(std::shared_ptr<juce::AudioProcessor> plugin);
    void insertPlugin(int index, std::shared_ptr<juce::AudioProcessor> plugin);
    void removePlugin(int index);
    void movePlugin(int fromIndex, int toIndex);
    
    void prepareToPlay(double sampleRate, int samplesPerBlock) override;
    void releaseResources() override;
    void processBlock(juce::AudioBuffer<float>& buffer,
                       juce::MidiBuffer& midiMessages) override;
    
    bool hasEditor() const override { return false; }
    juce::AudioProcessorEditor* createEditor() override { return nullptr; }
    
    const juce::String getName() const override { return m_name; }
    bool acceptsMidi() const override { return m_type == TrackType::Instrument; }
    bool producesMidi() const override { return false; }
    double getTailLengthSeconds() const override { return 0.0; }
    
    int getNumPrograms() override { return 1; }
    int getCurrentProgram() override { return 0; }
    void setCurrentProgram(int index) override {}
    const juce::String getProgramName(int index) override { return {}; }
    void changeProgramName(int index, const juce::String& newName) override {}
    
    void getStateInformation(juce::MemoryBlock& destData) override;
    void setStateInformation(const void* data, int sizeInBytes) override;
    
    void audioProcessorChanged(juce::AudioProcessor* processor,
                             const juce::AudioProcessor::ChangeDetails& details) override;
    
private:
    TrackType m_type;
    juce::String m_name;
    
    double m_volume = 1.0;
    double m_pan = 0.0;
    bool m_muted = false;
    bool m_solo = false;
    
    std::vector<std::shared_ptr<juce::AudioProcessor>> m_plugins;
    
    JUCE_DECLARE_NON_COPYABLE_WITH_LEAK_DETECTOR(Track)
};

}
