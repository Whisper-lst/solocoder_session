#pragma once

#include "ms/Core.h"
#include <juce_gui_basics/juce_gui_basics.h>
#include <juce_audio_basics/juce_audio_basics.h>
#include <map>
#include <memory>

namespace ms {

class TypingKeyboardSimulator : public juce::KeyListener,
                                  public juce::ChangeBroadcaster
{
public:
    TypingKeyboardSimulator();
    ~TypingKeyboardSimulator() override;
    
    void setBaseOctave(int octave);
    int getBaseOctave() const { return m_baseOctave; }
    
    void setVelocity(int velocity);
    int getVelocity() const { return m_velocity; }
    
    bool keyPressed(const juce::KeyPress& key, juce::Component* /*originatingComponent*/) override;
    bool keyStateChanged(bool /*isKeyDown*/, juce::Component* /*originatingComponent*/) override;
    
    bool isNoteOn(int midiNote) const;
    const juce::MidiBuffer& getPendingMidiMessages() const { return m_pendingMessages; }
    void clearPendingMessages();
    
    void addMidiListener(juce::MidiKeyboardState::Listener* listener);
    void removeMidiListener(juce::MidiKeyboardState::Listener* listener);
    
    void processNextMidiBuffer(juce::MidiBuffer& buffer, int numSamples);
    
private:
    int m_baseOctave = 4;
    int m_velocity = 100;
    
    std::map<int, int> m_keyMap;
    std::map<int, bool> m_activeNotes;
    std::map<int, int> m_noteToKey;
    
    juce::MidiBuffer m_pendingMessages;
    juce::MidiKeyboardState m_keyboardState;
    
    void initializeKeyMap();
    int keyCodeToMidiNote(int keyCode);
    
    JUCE_DECLARE_NON_COPYABLE_WITH_LEAK_DETECTOR(TypingKeyboardSimulator)
};

}
