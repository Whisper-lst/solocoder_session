#include "ms/MidiInputManager.h"
#include <juce_core/juce_core.h>

namespace ms {

MidiInputManager& MidiInputManager::getInstance()
{
    static MidiInputManager instance;
    return instance;
}

MidiInputManager::MidiInputManager()
{
}

MidiInputManager::~MidiInputManager()
{
    shutdown();
}

void MidiInputManager::initialize(juce::AudioDeviceManager& deviceManager)
{
    juce::GenericScopedLock<juce::CriticalSection> lock(m_lock);
    
    if (m_initialized)
        return;
    
    m_deviceManager = &deviceManager;
    m_initialized = true;
    
    m_deviceManager->addMidiInputCallback(juce::String(), this);
    
    DBG("MidiInputManager initialized");
}

void MidiInputManager::shutdown()
{
    juce::GenericScopedLock<juce::CriticalSection> lock(m_lock);
    
    if (!m_initialized)
        return;
    
    if (m_deviceManager)
    {
        m_deviceManager->removeMidiInputCallback(juce::String(), this);
    }
    
    m_initialized = false;
    DBG("MidiInputManager shutdown");
}

std::vector<juce::String> MidiInputManager::getAvailableInputDevices() const
{
    juce::GenericScopedLock<juce::CriticalSection> lock(m_lock);
    
    std::vector<juce::String> devices;
    
    if (m_deviceManager)
    {
        for (const auto& type : m_deviceManager->getAvailableMidiDeviceTypes())
        {
            for (const auto& device : type->getDevices())
            {
                if (type->canMidiInput(device))
                {
                    devices.push_back(device);
                }
            }
        }
    }
    
    return devices;
}

std::vector<juce::String> MidiInputManager::getAvailableOutputDevices() const
{
    juce::GenericScopedLock<juce::CriticalSection> lock(m_lock);
    
    std::vector<juce::String> devices;
    
    if (m_deviceManager)
    {
        for (const auto& type : m_deviceManager->getAvailableMidiDeviceTypes())
        {
            for (const auto& device : type->getDevices())
            {
                if (type->canMidiOutput(device))
                {
                    devices.push_back(device);
                }
            }
        }
    }
    
    return devices;
}

bool MidiInputManager::isInputDeviceEnabled(const juce::String& deviceName) const
{
    juce::GenericScopedLock<juce::CriticalSection> lock(m_lock);
    
    if (!m_deviceManager)
        return false;
    
    return m_deviceManager->isMidiInputDeviceEnabled(deviceName);
}

bool MidiInputManager::isOutputDeviceEnabled(const juce::String& deviceName) const
{
    juce::GenericScopedLock<juce::CriticalSection> lock(m_lock);
    
    if (!m_deviceManager)
        return false;
    
    return m_deviceManager->isMidiOutputDeviceEnabled(deviceName);
}

bool MidiInputManager::enableInputDevice(const juce::String& deviceName)
{
    juce::GenericScopedLock<juce::CriticalSection> lock(m_lock);
    
    if (!m_deviceManager)
        return false;
    
    if (isInputDeviceEnabled(deviceName))
        return true;
    
    m_deviceManager->setMidiInputDeviceEnabled(deviceName, true);
    sendChangeMessage();
    DBG("Enabled MIDI input: " << deviceName);
    return true;
}

bool MidiInputManager::enableOutputDevice(const juce::String& deviceName)
{
    juce::GenericScopedLock<juce::CriticalSection> lock(m_lock);
    
    if (!m_deviceManager)
        return false;
    
    if (isOutputDeviceEnabled(deviceName))
        return true;
    
    m_deviceManager->setMidiOutputDeviceEnabled(deviceName, true);
    sendChangeMessage();
    DBG("Enabled MIDI output: " << deviceName);
    return true;
}

void MidiInputManager::disableInputDevice(const juce::String& deviceName)
{
    juce::GenericScopedLock<juce::CriticalSection> lock(m_lock);
    
    if (!m_deviceManager)
        return;
    
    if (!isInputDeviceEnabled(deviceName))
        return;
    
    m_deviceManager->setMidiInputDeviceEnabled(deviceName, false);
    sendChangeMessage();
    DBG("Disabled MIDI input: " << deviceName);
}

void MidiInputManager::disableOutputDevice(const juce::String& deviceName)
{
    juce::GenericScopedLock<juce::CriticalSection> lock(m_lock);
    
    if (!m_deviceManager)
        return;
    
    if (!isOutputDeviceEnabled(deviceName))
        return;
    
    m_deviceManager->setMidiOutputDeviceEnabled(deviceName, false);
    sendChangeMessage();
    DBG("Disabled MIDI output: " << deviceName);
}

void MidiInputManager::enableAllInputDevices()
{
    auto devices = getAvailableInputDevices();
    for (const auto& device : devices)
    {
        enableInputDevice(device);
    }
}

void MidiInputManager::enableAllOutputDevices()
{
    auto devices = getAvailableOutputDevices();
    for (const auto& device : devices)
    {
        enableOutputDevice(device);
    }
}

void MidiInputManager::disableAllDevices()
{
    juce::GenericScopedLock<juce::CriticalSection> lock(m_lock);
    
    if (!m_deviceManager)
        return;
    
    auto inputDevices = getAvailableInputDevices();
    for (const auto& device : inputDevices)
    {
        disableInputDevice(device);
    }
    
    auto outputDevices = getAvailableOutputDevices();
    for (const auto& device : outputDevices)
    {
        disableOutputDevice(device);
    }
}

void MidiInputManager::handleIncomingMidiMessage(juce::MidiInput* source,
                                                   const juce::MidiMessage& message)
{
    juce::ignoreUnused(source);
    
    juce::GenericScopedLock<juce::CriticalSection> lock(m_lock);
    
    m_pendingMessages.addEvent(message, 0);
    
    if (message.isNoteOn() && message.getVelocity() > 0)
    {
        DBG("MIDI Note ON: " << message.getNoteNumber() 
            << " velocity: " << message.getVelocity());
        
        m_keyboardState.noteOn(message.getChannel(),
                                message.getNoteNumber(),
                                static_cast<float>(message.getVelocity()) / 127.0f);
    }
    else if (message.isNoteOff() || 
             (message.isNoteOn() && message.getVelocity() == 0))
    {
        DBG("MIDI Note OFF: " << message.getNoteNumber());
        
        m_keyboardState.noteOff(message.getChannel(),
                                 message.getNoteNumber(),
                                 static_cast<float>(message.getVelocity()) / 127.0f);
    }
    
    sendChangeMessage();
}

void MidiInputManager::clearPendingMessages()
{
    juce::GenericScopedLock<juce::CriticalSection> lock(m_lock);
    m_pendingMessages.clear();
}

void MidiInputManager::processNextMidiBuffer(juce::MidiBuffer& buffer, int numSamples)
{
    juce::GenericScopedLock<juce::CriticalSection> lock(m_lock);
    
    for (const auto metadata : m_pendingMessages)
    {
        buffer.addEvent(metadata.getMessage(), metadata.samplePosition);
    }
    
    m_pendingMessages.clear();
}

void MidiInputManager::addMidiListener(juce::MidiKeyboardState::Listener* listener)
{
    m_keyboardState.addListener(listener);
}

void MidiInputManager::removeMidiListener(juce::MidiKeyboardState::Listener* listener)
{
    m_keyboardState.removeListener(listener);
}

}
