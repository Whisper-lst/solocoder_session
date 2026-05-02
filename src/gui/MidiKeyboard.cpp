#include "ms/gui/MidiKeyboard.h"
#include <juce_core/juce_core.h>
#include <cmath>

namespace ms {
namespace gui {

MidiKeyboard::MidiKeyboard(juce::MidiKeyboardState& state,
                           juce::MidiKeyboardComponent::Orientation orientation)
    : m_keyboardState(state),
      m_orientation(orientation)
{
    m_keyboardState.addListener(this);
    setWantsKeyboardFocus(true);
}

MidiKeyboard::~MidiKeyboard()
{
    m_keyboardState.removeListener(this);
}

bool MidiKeyboard::isBlackKey(int note) const
{
    int noteInOctave = note % 12;
    return noteInOctave == 1 || noteInOctave == 3 || 
           noteInOctave == 6 || noteInOctave == 8 || 
           noteInOctave == 10;
}

void MidiKeyboard::setMidiChannel(int channel)
{
    m_midiChannel = juce::jlimit(1, 16, channel);
}

void MidiKeyboard::setVelocity(int velocity)
{
    m_velocity = juce::jlimit(1, 127, velocity);
}

void MidiKeyboard::setBaseOctave(int octave)
{
    if (m_baseOctave == octave)
        return;
    
    m_baseOctave = juce::jlimit(0, 8, octave);
    sendChangeMessage();
    m_listeners.call([&](Listener& l) { l.octaveChanged(m_baseOctave); });
}

void MidiKeyboard::setRange(int startNote, int endNote)
{
    m_startNote = juce::jlimit(0, 127, startNote);
    m_endNote = juce::jlimit(m_startNote, 127, endNote);
}

void MidiKeyboard::getRange(int& startNote, int& endNote) const
{
    startNote = m_startNote;
    endNote = m_endNote;
}

void MidiKeyboard::setKeyWidth(float width)
{
    m_keyWidth = width;
}

juce::Rectangle<float> MidiKeyboard::getKeyBounds(int note)
{
    if (note < m_startNote || note > m_endNote)
        return juce::Rectangle<float>();
    
    int whiteNotesBefore = 0;
    for (int n = m_startNote; n < note; ++n)
    {
        if (!isBlackKey(n))
            whiteNotesBefore++;
    }
    
    float x = whiteNotesBefore * m_keyWidth;
    float y = 0.0f;
    float width = m_keyWidth;
    float height = static_cast<float>(getHeight());
    
    if (isBlackKey(note))
    {
        x -= m_keyWidth * 0.35f;
        width = m_keyWidth * 0.7f;
        height *= 0.6f;
    }
    
    return juce::Rectangle<float>(x, y, width, height);
}

int MidiKeyboard::getNoteAtPosition(const juce::Point<float>& position)
{
    for (int note = m_endNote; note >= m_startNote; --note)
    {
        if (isBlackKey(note))
        {
            auto bounds = getKeyBounds(note);
            if (bounds.contains(position))
                return note;
        }
    }
    
    for (int note = m_startNote; note <= m_endNote; ++note)
    {
        if (!isBlackKey(note))
        {
            auto bounds = getKeyBounds(note);
            if (bounds.contains(position))
                return note;
        }
    }
    
    return -1;
}

void MidiKeyboard::resized()
{
}

void MidiKeyboard::paint(juce::Graphics& g)
{
    g.fillAll(getLookAndFeel().findColour(juce::ResizableWindow::backgroundColourId));
    
    auto& lf = getLookAndFeel();
    
    for (int note = m_startNote; note <= m_endNote; ++note)
    {
        if (!isBlackKey(note))
        {
            auto bounds = getKeyBounds(note);
            
            if (m_noteOn[note])
            {
                g.setColour(lf.findColour(juce::TextButton::buttonOnColourId));
            }
            else
            {
                g.setColour(juce::Colours::white);
            }
            
            g.fillRect(bounds);
            
            g.setColour(juce::Colours::black.withAlpha(0.3f));
            g.drawRect(bounds, 1.0f);
        }
    }
    
    for (int note = m_startNote; note <= m_endNote; ++note)
    {
        if (isBlackKey(note))
        {
            auto bounds = getKeyBounds(note);
            
            if (m_noteOn[note])
            {
                g.setColour(lf.findColour(juce::TextButton::buttonOnColourId).brighter(0.3f));
            }
            else
            {
                g.setColour(juce::Colours::black);
            }
            
            g.fillRect(bounds);
            
            g.setColour(juce::Colours::white.withAlpha(0.2f));
            g.drawRect(bounds, 1.0f);
        }
    }
}

void MidiKeyboard::mouseDown(const juce::MouseEvent& event)
{
    int note = getNoteAtPosition(event.position);
    
    if (note >= 0 && !m_noteOn[note])
    {
        m_noteOn[note] = true;
        m_mouseNoteOn[note] = 1;
        
        m_keyboardState.noteOn(m_midiChannel, note, static_cast<float>(m_velocity) / 127.0f);
        
        m_listeners.call([&](Listener& l) { l.noteOn(note, m_velocity); });
        
        repaint();
    }
}

void MidiKeyboard::mouseDrag(const juce::MouseEvent& event)
{
    int note = getNoteAtPosition(event.position);
    
    std::map<int, bool> newNotesOn;
    if (note >= 0)
        newNotesOn[note] = true;
    
    for (auto& pair : m_mouseNoteOn)
    {
        int oldNote = pair.first;
        
        if (!newNotesOn[oldNote])
        {
            m_noteOn[oldNote] = false;
            pair.second = 0;
            
            m_keyboardState.noteOff(m_midiChannel, oldNote, 0.0f);
            
            m_listeners.call([&](Listener& l) { l.noteOff(oldNote, 0); });
        }
    }
    
    m_mouseNoteOn.clear();
    
    if (note >= 0 && !m_noteOn[note])
    {
        m_noteOn[note] = true;
        m_mouseNoteOn[note] = 1;
        
        m_keyboardState.noteOn(m_midiChannel, note, static_cast<float>(m_velocity) / 127.0f);
        
        m_listeners.call([&](Listener& l) { l.noteOn(note, m_velocity); });
    }
    
    repaint();
}

void MidiKeyboard::mouseUp(const juce::MouseEvent& /*event*/)
{
    for (auto& pair : m_mouseNoteOn)
    {
        int note = pair.first;
        if (m_noteOn[note])
        {
            m_noteOn[note] = false;
            pair.second = 0;
            
            m_keyboardState.noteOff(m_midiChannel, note, 0.0f);
            
            m_listeners.call([&](Listener& l) { l.noteOff(note, 0); });
        }
    }
    
    m_mouseNoteOn.clear();
    repaint();
}

bool MidiKeyboard::keyPressed(const juce::KeyPress& key, juce::Component* originatingComponent)
{
    juce::ignoreUnused(originatingComponent);
    return false;
}

bool MidiKeyboard::keyStateChanged(bool /*isKeyDown*/, juce::Component* /*originatingComponent*/)
{
    return false;
}

void MidiKeyboard::handleNoteOn(juce::MidiKeyboardState* /*source*/,
                                  int /*midiChannel*/,
                                  int midiNoteNumber,
                                  float /*velocity*/)
{
    m_noteOn[midiNoteNumber] = true;
    repaint();
}

void MidiKeyboard::handleNoteOff(juce::MidiKeyboardState* /*source*/,
                                   int /*midiChannel*/,
                                   int midiNoteNumber,
                                   float /*velocity*/)
{
    m_noteOn[midiNoteNumber] = false;
    repaint();
}

}
}
