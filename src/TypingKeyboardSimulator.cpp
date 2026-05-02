#include "ms/TypingKeyboardSimulator.h"
#include <juce_core/juce_core.h>

namespace ms {

TypingKeyboardSimulator::TypingKeyboardSimulator()
{
    initializeKeyMap();
}

TypingKeyboardSimulator::~TypingKeyboardSimulator()
{
}

void TypingKeyboardSimulator::initializeKeyMap()
{
    m_keyMap.clear();
    m_noteToKey.clear();
    
    int baseC = 48;
    
    m_keyMap['Z'] = baseC + 0;
    m_keyMap['S'] = baseC + 1;
    m_keyMap['X'] = baseC + 2;
    m_keyMap['D'] = baseC + 3;
    m_keyMap['C'] = baseC + 4;
    m_keyMap['V'] = baseC + 5;
    m_keyMap['G'] = baseC + 6;
    m_keyMap['B'] = baseC + 7;
    m_keyMap['H'] = baseC + 8;
    m_keyMap['N'] = baseC + 9;
    m_keyMap['J'] = baseC + 10;
    m_keyMap['M'] = baseC + 11;
    
    m_keyMap[','] = baseC + 12;
    m_keyMap['L'] = baseC + 13;
    m_keyMap['.'] = baseC + 14;
    
    m_keyMap['Q'] = baseC + 12;
    m_keyMap['2'] = baseC + 13;
    m_keyMap['W'] = baseC + 14;
    m_keyMap['3'] = baseC + 15;
    m_keyMap['E'] = baseC + 16;
    m_keyMap['R'] = baseC + 17;
    m_keyMap['5'] = baseC + 18;
    m_keyMap['T'] = baseC + 19;
    m_keyMap['6'] = baseC + 20;
    m_keyMap['Y'] = baseC + 21;
    m_keyMap['7'] = baseC + 22;
    m_keyMap['U'] = baseC + 23;
    
    m_keyMap['I'] = baseC + 24;
    m_keyMap['9'] = baseC + 25;
    m_keyMap['O'] = baseC + 26;
    m_keyMap['0'] = baseC + 27;
    m_keyMap['P'] = baseC + 28;
    m_keyMap['['] = baseC + 29;
    m_keyMap[']'] = baseC + 31;
    
    for (const auto& pair : m_keyMap)
    {
        m_noteToKey[pair.second] = pair.first;
    }
}

int TypingKeyboardSimulator::keyCodeToMidiNote(int keyCode)
{
    auto it = m_keyMap.find(keyCode);
    if (it != m_keyMap.end())
    {
        return it->second + m_baseOctave * 12 - 48;
    }
    return -1;
}

void TypingKeyboardSimulator::setBaseOctave(int octave)
{
    m_baseOctave = juce::jlimit(0, 8, octave);
    sendChangeMessage();
}

void TypingKeyboardSimulator::setVelocity(int velocity)
{
    m_velocity = juce::jlimit(1, 127, velocity);
    sendChangeMessage();
}

bool TypingKeyboardSimulator::keyPressed(const juce::KeyPress& key,
                                           juce::Component* /*originatingComponent*/)
{
    int keyCode = key.getKeyCode();
    
    if (keyCode == juce::KeyPress::F1Key)
    {
        setBaseOctave(m_baseOctave - 1);
        return true;
    }
    
    if (keyCode == juce::KeyPress::F2Key)
    {
        setBaseOctave(m_baseOctave + 1);
        return true;
    }
    
    int midiNote = keyCodeToMidiNote(keyCode);
    if (midiNote < 0 || midiNote > 127)
        return false;
    
    if (m_activeNotes[midiNote])
        return true;
    
    m_activeNotes[midiNote] = true;
    
    m_keyboardState.noteOn(1, midiNote, static_cast<float>(m_velocity) / 127.0f);
    
    auto message = juce::MidiMessage::noteOn(1, midiNote, static_cast<uint8_t>(m_velocity));
    m_pendingMessages.addEvent(message, 0);
    
    sendChangeMessage();
    
    DBG("Note ON: " << midiNote << " (key: " << (char)keyCode << ") velocity: " << m_velocity);
    
    return true;
}

bool TypingKeyboardSimulator::keyStateChanged(bool /*isKeyDown*/,
                                                juce::Component* /*originatingComponent*/)
{
    return false;
}

bool TypingKeyboardSimulator::isNoteOn(int midiNote) const
{
    auto it = m_activeNotes.find(midiNote);
    return it != m_activeNotes.end() && it->second;
}

void TypingKeyboardSimulator::clearPendingMessages()
{
    m_pendingMessages.clear();
}

void TypingKeyboardSimulator::addMidiListener(juce::MidiKeyboardState::Listener* listener)
{
    m_keyboardState.addListener(listener);
}

void TypingKeyboardSimulator::removeMidiListener(juce::MidiKeyboardState::Listener* listener)
{
    m_keyboardState.removeListener(listener);
}

void TypingKeyboardSimulator::processNextMidiBuffer(juce::MidiBuffer& buffer, int numSamples)
{
    for (const auto metadata : m_pendingMessages)
    {
        const auto message = metadata.getMessage();
        
        if (message.isNoteOn() && message.getVelocity() > 0)
        {
            m_keyboardState.noteOn(message.getChannel(),
                                    message.getNoteNumber(),
                                    static_cast<float>(message.getVelocity()) / 127.0f);
        }
        else if (message.isNoteOff() || 
                 (message.isNoteOn() && message.getVelocity() == 0))
        {
            m_keyboardState.noteOff(message.getChannel(),
                                     message.getNoteNumber(),
                                     static_cast<float>(message.getVelocity()) / 127.0f);
        }
        
        buffer.addEvent(message, metadata.samplePosition);
    }
    
    m_pendingMessages.clear();
    
    auto currentTime = juce::Time::getMillisecondCounterHiRes() * 0.001;
    for (int i = 1; i <= 16; ++i)
    {
        m_keyboardState.processNextMidiBuffer(buffer, 0, numSamples, i, true);
    }
}

}
