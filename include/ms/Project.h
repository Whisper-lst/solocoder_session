#pragma once

#include "ms/Core.h"
#include "ms/Track.h"
#include <juce_audio_processors/juce_audio_processors.h>
#include <juce_core/juce_core.h>
#include <vector>
#include <memory>
#include <string>

namespace ms {

class Project : public juce::AudioProcessor,
                 public juce::AudioProcessorListener,
                 public juce::ChangeBroadcaster
{
public:
    Project();
    ~Project() override;
    
    juce::String getName() const { return m_name; }
    void setName(const juce::String& name);
    
    juce::File getFile() const { return m_file; }
    void setFile(const juce::File& file);
    
    int getSampleRate() const { return m_sampleRate; }
    void setSampleRate(int sampleRate);
    
    TimeSignature getTimeSignature() const { return m_timeSignature; }
    void setTimeSignature(const TimeSignature& signature);
    
    double getTempo() const { return m_tempo; }
    void setTempo(double tempo);
    
    int64_t getCurrentPosition() const { return m_currentPosition; }
    void setCurrentPosition(int64_t position);
    
    int64_t getLoopStart() const { return m_loopStart; }
    void setLoopStart(int64_t position);
    
    int64_t getLoopEnd() const { return m_loopEnd; }
    void setLoopEnd(int64_t position);
    
    bool isLooping() const { return m_looping; }
    void setLooping(bool looping);
    
    int getNumTracks() const { return static_cast<int>(m_tracks.size()); }
    std::shared_ptr<Track> getTrack(int index) const;
    
    int addTrack(Track::TrackType type = Track::TrackType::Audio,
                 const juce::String& name = juce::String());
    void insertTrack(int index, std::shared_ptr<Track> track);
    void removeTrack(int index);
    void moveTrack(int fromIndex, int toIndex);
    
    std::shared_ptr<Track> getMasterTrack() const { return m_masterTrack; }
    
    void prepareToPlay(double sampleRate, int samplesPerBlock) override;
    void releaseResources() override;
    void processBlock(juce::AudioBuffer<float>& buffer,
                       juce::MidiBuffer& midiMessages) override;
    
    bool hasEditor() const override { return false; }
    juce::AudioProcessorEditor* createEditor() override { return nullptr; }
    
    const juce::String getName() const override { return m_name; }
    bool acceptsMidi() const override { return true; }
    bool producesMidi() const override { return true; }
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
    
    bool save();
    bool saveAs(const juce::File& file);
    bool load(const juce::File& file);
    
private:
    juce::String m_name = "Untitled Project";
    juce::File m_file;
    
    int m_sampleRate = DEFAULT_SAMPLE_RATE;
    TimeSignature m_timeSignature;
    double m_tempo = 120.0;
    
    int64_t m_currentPosition = 0;
    int64_t m_loopStart = 0;
    int64_t m_loopEnd = 0;
    bool m_looping = false;
    
    std::vector<std::shared_ptr<Track>> m_tracks;
    std::shared_ptr<Track> m_masterTrack;
    
    JUCE_DECLARE_NON_COPYABLE_WITH_LEAK_DETECTOR(Project)
};

}
