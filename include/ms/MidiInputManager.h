#pragma once

#include "ms/Core.h"
#include <juce_audio_devices/juce_audio_devices.h>
#include <juce_core/juce_core.h>
#include <vector>
#include <memory>
#include <string>

namespace ms {

class MidiInputManager : public juce::AudioDeviceManager::MidiCallback,
                          public juce::ChangeBroadcaster
{
public:
    static MidiInputManager& getInstance();
    
    ~MidiInputManager() override;
    
    void initialize(juce::AudioDeviceManager& deviceManager);
    void shutdown();
    
    std::vector<juce::String> getAvailableInputDevices() const;
    std::vector<juce::String> getAvailableOutputDevices() const;
    
    bool isInputDeviceEnabled(const juce::String& deviceName) const;
    bool isOutputDeviceEnabled(const juce::String& deviceName) const;
    
    bool enableInputDevice(const juce::String& deviceName);
    bool enableOutputDevice(const juce::String& deviceName);
    
    void disableInputDevice(const juce::String& deviceName);
    void disableOutputDevice(const juce::String& deviceName);
    
    void enableAllInputDevices();
    void enableAllOutputDevices();
    void disableAllDevices();
    
    void handleIncomingMidiMessage(juce::MidiInput* source,
                                    const juce::MidiMessage& message) override;
    
    const juce::MidiBuffer& getPendingMidiMessages() const { return m_pendingMessages; }
    void clearPendingMessages();
    
    void processNextMidiBuffer(juce::MidiBuffer& buffer, int numSamples);
    
    void addMidiListener(juce::MidiKeyboardState::Listener* listener);
    void removeMidiListener(juce::MidiKeyboardState::Listener* listener);
    
private:
    MidiInputManager();
    
    juce::AudioDeviceManager* m_deviceManager = nullptr;
    bool m_initialized = false;
    
    juce::MidiBuffer m_pendingMessages;
    juce::MidiKeyboardState m_keyboardState;
    
    mutable juce::CriticalSection m_lock;
    
    JUCE_DECLARE_NON_COPYABLE_WITH_LEAK_DETECTOR(MidiInputManager)
};

}
