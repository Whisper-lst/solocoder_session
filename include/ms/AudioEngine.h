#pragma once

#include "ms/Core.h"
#include "ms/TypingKeyboardSimulator.h"
#include "ms/MidiInputManager.h"
#include <juce_audio_processors/juce_audio_processors.h>

namespace ms {

class AudioEngine : public juce::AudioIODeviceCallback,
                      public juce::ChangeBroadcaster,
                      public juce::AudioProcessor::Listener
{
public:
    static AudioEngine& getInstance();
    
    ~AudioEngine() override;
    
    void initialize(const AudioSettings& settings = AudioSettings());
    void shutdown();
    
    void start();
    void stop();
    
    bool isInitialized() const { return m_initialized; }
    bool isRunning() const { return m_running; }
    
    AudioSettings getSettings() const { return m_settings; }
    void setSettings(const AudioSettings& settings);
    
    juce::AudioDeviceManager& getDeviceManager() { return m_deviceManager; }
    const juce::AudioDeviceManager& getDeviceManager() const { return m_deviceManager; }
    
    juce::KnownPluginList& getPluginList() { return m_pluginList; }
    const juce::KnownPluginList& getPluginList() const { return m_pluginList; }
    
    TypingKeyboardSimulator& getTypingKeyboard() { return m_typingKeyboard; }
    const TypingKeyboardSimulator& getTypingKeyboard() const { return m_typingKeyboard; }
    
    MidiInputManager& getMidiInputManager() { return m_midiInputManager; }
    const MidiInputManager& getMidiInputManager() const { return m_midiInputManager; }
    
    juce::MidiKeyboardState& getMidiKeyboardState() { return m_midiKeyboardState; }
    const juce::MidiKeyboardState& getMidiKeyboardState() const { return m_midiKeyboardState; }
    
    int getSampleRate() const;
    int getBlockSize() const;
    
    void setCurrentInstrumentTrack(std::shared_ptr<Track> track);
    std::shared_ptr<Track> getCurrentInstrumentTrack() const { return m_currentInstrumentTrack; }
    
    void audioDeviceIOCallbackWithContext(
        const float** inputChannelData,
        int numInputChannels,
        float** outputChannelData,
        int numOutputChannels,
        int numSamples,
        const juce::AudioIODeviceCallbackContext& context) override;
    
    void audioDeviceAboutToStart(juce::AudioIODevice* device) override;
    void audioDeviceStopped() override;
    void audioDeviceError(const juce::String& errorMessage) override;
    
    void audioProcessorChanged(juce::AudioProcessor* processor,
                             const juce::AudioProcessor::ChangeDetails& details) override;
    
private:
    AudioEngine();
    
    bool m_initialized = false;
    bool m_running = false;
    
    AudioSettings m_settings;
    
    juce::AudioDeviceManager m_deviceManager;
    juce::KnownPluginList m_pluginList;
    
    juce::AudioFormatManager m_formatManager;
    juce::AudioBuffer<float> m_inputBuffer;
    
    TypingKeyboardSimulator m_typingKeyboard;
    MidiInputManager m_midiInputManager;
    juce::MidiKeyboardState m_midiKeyboardState;
    
    std::shared_ptr<Track> m_currentInstrumentTrack;
    
    std::vector<std::function<void(AudioBuffer&, MidiBuffer&, int)>> m_audioProcessors;
    
    JUCE_DECLARE_NON_COPYABLE_WITH_LEAK_DETECTOR(AudioEngine)
};

}
