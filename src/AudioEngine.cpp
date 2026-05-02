#include "ms/AudioEngine.h"
#include "ms/Project.h"
#include "ms/Track.h"
#include <juce_core/juce_core.h>
#include <mutex>

namespace ms {

AudioEngine& AudioEngine::getInstance()
{
    static AudioEngine instance;
    return instance;
}

AudioEngine::AudioEngine()
{
    m_formatManager.registerBasicFormats();
}

AudioEngine::~AudioEngine()
{
    shutdown();
}

void AudioEngine::initialize(const AudioSettings& settings)
{
    if (m_initialized)
        return;
    
    m_settings = settings;
    
    auto setup = m_deviceManager.initialiseWithDefaultDevices(
        m_settings.numInputChannels,
        m_settings.numOutputChannels);
    
    if (setup.failed())
    {
        DBG("Audio device initialization failed: " << setup.getErrorMessage());
        return;
    }
    
    m_midiInputManager.initialize(m_deviceManager);
    m_midiInputManager.enableAllInputDevices();
    
    m_deviceManager.addAudioCallback(this);
    m_initialized = true;
    
    sendChangeMessage();
    DBG("AudioEngine initialized");
}

void AudioEngine::shutdown()
{
    if (!m_initialized)
        return;
    
    m_midiInputManager.shutdown();
    
    m_deviceManager.removeAudioCallback(this);
    m_deviceManager.closeAudioDevice();
    m_initialized = false;
    m_running = false;
    
    sendChangeMessage();
    DBG("AudioEngine shutdown");
}

void AudioEngine::start()
{
    if (m_running)
        return;
    
    m_running = true;
    sendChangeMessage();
    DBG("AudioEngine started");
}

void AudioEngine::stop()
{
    if (!m_running)
        return;
    
    m_running = false;
    sendChangeMessage();
    DBG("AudioEngine stopped");
}

void AudioEngine::setSettings(const AudioSettings& settings)
{
    if (m_settings == settings)
        return;
    
    bool wasRunning = m_running;
    if (wasRunning)
        stop();
    
    shutdown();
    initialize(settings);
    
    if (wasRunning)
        start();
    
    m_settings = settings;
    sendChangeMessage();
}

void AudioEngine::setCurrentInstrumentTrack(std::shared_ptr<Track> track)
{
    if (m_currentInstrumentTrack == track)
        return;
    
    m_currentInstrumentTrack = track;
    sendChangeMessage();
    DBG("Current instrument track set to: " << (track ? track->getName() : "None"));
}

int AudioEngine::getSampleRate() const
{
    auto* device = m_deviceManager.getCurrentAudioDevice();
    if (device)
        return static_cast<int>(device->getCurrentSampleRate());
    return m_settings.sampleRate;
}

int AudioEngine::getBlockSize() const
{
    auto* device = m_deviceManager.getCurrentAudioDevice();
    if (device)
        return device->getCurrentBufferSizeSamples();
    return m_settings.blockSize;
}

void AudioEngine::audioDeviceIOCallbackWithContext(
    const float** inputChannelData,
    int numInputChannels,
    float** outputChannelData,
    int numOutputChannels,
    int numSamples,
    const juce::AudioIODeviceCallbackContext& /*context*/)
{
    if (!m_running)
    {
        for (int i = 0; i < numOutputChannels; ++i)
            juce::FloatVectorOperations::clear(outputChannelData[i], numSamples);
        return;
    }
    
    if (m_inputBuffer.getNumChannels() != numInputChannels || 
        m_inputBuffer.getNumSamples() != numSamples)
    {
        m_inputBuffer.setSize(numInputChannels, numSamples);
    }
    
    for (int ch = 0; ch < numInputChannels; ++ch)
    {
        m_inputBuffer.copyFrom(ch, 0, inputChannelData[ch], numSamples);
    }
    
    MidiBuffer midi;
    
    m_typingKeyboard.processNextMidiBuffer(midi, numSamples);
    m_midiInputManager.processNextMidiBuffer(midi, numSamples);
    
    if (m_currentInstrumentTrack)
    {
        juce::AudioBuffer<float> trackBuffer(numOutputChannels > 0 ? numOutputChannels : 2, numSamples);
        trackBuffer.clear();
        
        m_currentInstrumentTrack->processBlock(trackBuffer, midi);
        
        int copyChannels = std::min(trackBuffer.getNumChannels(), numOutputChannels);
        for (int ch = 0; ch < copyChannels; ++ch)
        {
            juce::FloatVectorOperations::add(outputChannelData[ch],
                                              trackBuffer.getReadPointer(ch),
                                              numSamples);
        }
    }
    
    for (auto& processor : m_audioProcessors)
    {
        processor(m_inputBuffer, midi, numSamples);
    }
}

void AudioEngine::audioDeviceAboutToStart(juce::AudioIODevice* /*device*/)
{
    DBG("Audio device about to start");
}

void AudioEngine::audioDeviceStopped()
{
    DBG("Audio device stopped");
}

void AudioEngine::audioDeviceError(const juce::String& errorMessage)
{
    DBG("Audio device error: " << errorMessage);
}

void AudioEngine::audioProcessorChanged(juce::AudioProcessor* /*processor*/,
                                          const juce::AudioProcessor::ChangeDetails& /*details*/)
{
    sendChangeMessage();
}

}
