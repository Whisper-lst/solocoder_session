#pragma once

#include "ms/Core.h"
#include "ms/TypingKeyboardSimulator.h"
#include <juce_gui_basics/juce_gui_basics.h>
#include <juce_audio_basics/juce_audio_basics.h>
#include <memory>

namespace ms {
namespace gui {

class MidiKeyboard : public juce::Component,
                      public juce::MidiKeyboardState::Listener,
                      public juce::KeyListener,
                      public juce::ChangeBroadcaster
{
public:
    MidiKeyboard(juce::MidiKeyboardState& state,
                 juce::MidiKeyboardComponent::Orientation orientation 
                     = juce::MidiKeyboardComponent::horizontalKeyboard);
    
    ~MidiKeyboard() override;
    
    void setMidiChannel(int channel);
    int getMidiChannel() const { return m_midiChannel; }
    
    void setVelocity(int velocity);
    int getVelocity() const { return m_velocity; }
    
    void setBaseOctave(int octave);
    int getBaseOctave() const { return m_baseOctave; }
    
    void setRange(int startNote, int endNote);
    void getRange(int& startNote, int& endNote) const;
    
    void setKeyWidth(float width);
    float getKeyWidth() const { return m_keyWidth; }
    
    void resized() override;
    void paint(juce::Graphics& g) override;
    
    void mouseDown(const juce::MouseEvent& event) override;
    void mouseDrag(const juce::MouseEvent& event) override;
    void mouseUp(const juce::MouseEvent& event) override;
    
    bool keyPressed(const juce::KeyPress& key, juce::Component* originatingComponent) override;
    bool keyStateChanged(bool isKeyDown, juce::Component* originatingComponent) override;
    
    void handleNoteOn(juce::MidiKeyboardState* source, int midiChannel, int midiNoteNumber, float velocity) override;
    void handleNoteOff(juce::MidiKeyboardState* source, int midiChannel, int midiNoteNumber, float velocity) override;
    
    class Listener
    {
    public:
        virtual ~Listener() = default;
        virtual void noteOn(int note, int velocity) = 0;
        virtual void noteOff(int note, int velocity) = 0;
        virtual void octaveChanged(int newOctave) { juce::ignoreUnused(newOctave); }
    };
    
    void addListener(Listener* listener) { m_listeners.add(listener); }
    void removeListener(Listener* listener) { m_listeners.remove(listener); }
    
private:
    juce::MidiKeyboardState& m_keyboardState;
    juce::MidiKeyboardComponent::Orientation m_orientation;
    
    int m_midiChannel = 1;
    int m_velocity = 100;
    int m_baseOctave = 4;
    int m_startNote = 24;
    int m_endNote = 96;
    float m_keyWidth = 20.0f;
    
    std::map<int, bool> m_noteOn;
    std::map<int, int> m_mouseNoteOn;
    
    juce::ListenerList<Listener> m_listeners;
    
    bool isBlackKey(int note) const;
    int getNoteAtPosition(const juce::Point<float>& position);
    juce::Rectangle<float> getKeyBounds(int note);
    
    JUCE_DECLARE_NON_COPYABLE_WITH_LEAK_DETECTOR(MidiKeyboard)
};

}
}
