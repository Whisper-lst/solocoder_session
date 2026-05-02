#include "ms/Project.h"
#include <juce_core/juce_core.h>

namespace ms {

Project::Project()
{
    m_masterTrack = std::make_shared<Track>(Track::TrackType::Master, "Master");
}

Project::~Project()
{
    m_tracks.clear();
    m_masterTrack.reset();
}

void Project::setName(const juce::String& name)
{
    if (m_name == name)
        return;
    m_name = name;
    sendChangeMessage();
}

void Project::setFile(const juce::File& file)
{
    if (m_file == file)
        return;
    m_file = file;
    sendChangeMessage();
}

void Project::setSampleRate(int sampleRate)
{
    if (m_sampleRate == sampleRate)
        return;
    m_sampleRate = sampleRate;
    sendChangeMessage();
}

void Project::setTimeSignature(const TimeSignature& signature)
{
    if (m_timeSignature.beatsPerBar == signature.beatsPerBar &&
        m_timeSignature.beatValue == signature.beatValue)
        return;
    m_timeSignature = signature;
    sendChangeMessage();
}

void Project::setTempo(double tempo)
{
    if (m_tempo == tempo)
        return;
    m_tempo = tempo;
    sendChangeMessage();
}

void Project::setCurrentPosition(int64_t position)
{
    if (m_currentPosition == position)
        return;
    m_currentPosition = position;
    sendChangeMessage();
}

void Project::setLoopStart(int64_t position)
{
    if (m_loopStart == position)
        return;
    m_loopStart = position;
    sendChangeMessage();
}

void Project::setLoopEnd(int64_t position)
{
    if (m_loopEnd == position)
        return;
    m_loopEnd = position;
    sendChangeMessage();
}

void Project::setLooping(bool looping)
{
    if (m_looping == looping)
        return;
    m_looping = looping;
    sendChangeMessage();
}

std::shared_ptr<Track> Project::getTrack(int index) const
{
    if (index < 0 || index >= static_cast<int>(m_tracks.size()))
        return nullptr;
    return m_tracks[index];
}

int Project::addTrack(Track::TrackType type, const juce::String& name)
{
    juce::String trackName = name;
    if (trackName.isEmpty())
    {
        trackName = juce::String("Track ") + juce::String(m_tracks.size() + 1);
    }
    
    auto track = std::make_shared<Track>(type, trackName);
    track->addListener(this);
    m_tracks.push_back(track);
    
    sendChangeMessage();
    return static_cast<int>(m_tracks.size()) - 1;
}

void Project::insertTrack(int index, std::shared_ptr<Track> track)
{
    if (!track || index < 0 || index > static_cast<int>(m_tracks.size()))
        return;
    
    track->addListener(this);
    m_tracks.insert(m_tracks.begin() + index, track);
    sendChangeMessage();
}

void Project::removeTrack(int index)
{
    if (index < 0 || index >= static_cast<int>(m_tracks.size()))
        return;
    
    auto track = m_tracks[index];
    track->removeListener(this);
    m_tracks.erase(m_tracks.begin() + index);
    sendChangeMessage();
}

void Project::moveTrack(int fromIndex, int toIndex)
{
    if (fromIndex < 0 || fromIndex >= static_cast<int>(m_tracks.size()))
        return;
    if (toIndex < 0 || toIndex >= static_cast<int>(m_tracks.size()))
        return;
    if (fromIndex == toIndex)
        return;
    
    auto track = m_tracks[fromIndex];
    m_tracks.erase(m_tracks.begin() + fromIndex);
    m_tracks.insert(m_tracks.begin() + (toIndex < fromIndex ? toIndex : toIndex - 1), track);
    sendChangeMessage();
}

void Project::prepareToPlay(double sampleRate, int samplesPerBlock)
{
    m_masterTrack->prepareToPlay(sampleRate, samplesPerBlock);
    
    for (auto& track : m_tracks)
    {
        track->prepareToPlay(sampleRate, samplesPerBlock);
    }
    
    sendChangeMessage();
}

void Project::releaseResources()
{
    m_masterTrack->releaseResources();
    
    for (auto& track : m_tracks)
    {
        track->releaseResources();
    }
    
    sendChangeMessage();
}

void Project::processBlock(juce::AudioBuffer<float>& buffer,
                            juce::MidiBuffer& midiMessages)
{
    juce::AudioBuffer<float> masterBuffer(buffer.getNumChannels(), buffer.getNumSamples());
    masterBuffer.clear();
    
    for (auto& track : m_tracks)
    {
        juce::AudioBuffer<float> trackBuffer(buffer.getArrayOfWritePointers(),
                                               buffer.getNumChannels(),
                                               buffer.getNumSamples());
        trackBuffer.clear();
        
        juce::MidiBuffer trackMidi;
        
        track->processBlock(trackBuffer, trackMidi);
        
        for (int ch = 0; ch < masterBuffer.getNumChannels(); ++ch)
        {
            masterBuffer.addFrom(ch, 0, trackBuffer, ch, 0, trackBuffer.getNumSamples());
        }
    }
    
    m_masterTrack->processBlock(masterBuffer, midiMessages);
    
    for (int ch = 0; ch < buffer.getNumChannels(); ++ch)
    {
        buffer.copyFrom(ch, 0, masterBuffer, ch, 0, buffer.getNumSamples());
    }
}

void Project::getStateInformation(juce::MemoryBlock& destData)
{
    juce::ValueTree state("Project");
    state.setProperty("name", m_name, nullptr);
    state.setProperty("sampleRate", m_sampleRate, nullptr);
    state.setProperty("tempo", m_tempo, nullptr);
    state.setProperty("timeSignatureBeats", m_timeSignature.beatsPerBar, nullptr);
    state.setProperty("timeSignatureValue", m_timeSignature.beatValue, nullptr);
    state.setProperty("currentPosition", m_currentPosition, nullptr);
    state.setProperty("loopStart", m_loopStart, nullptr);
    state.setProperty("loopEnd", m_loopEnd, nullptr);
    state.setProperty("looping", m_looping, nullptr);
    
    juce::MemoryOutputStream stream(destData, false);
    state.writeToStream(stream);
}

void Project::setStateInformation(const void* data, int sizeInBytes)
{
    if (auto tree = juce::ValueTree::readFromData(data, static_cast<size_t>(sizeInBytes)))
    {
        if (tree.hasType("Project"))
        {
            m_name = tree.getProperty("name", m_name).toString();
            m_sampleRate = static_cast<int>(tree.getProperty("sampleRate", m_sampleRate));
            m_tempo = static_cast<double>(tree.getProperty("tempo", m_tempo));
            m_timeSignature.beatsPerBar = static_cast<int>(tree.getProperty("timeSignatureBeats", m_timeSignature.beatsPerBar));
            m_timeSignature.beatValue = static_cast<int>(tree.getProperty("timeSignatureValue", m_timeSignature.beatValue));
            m_currentPosition = static_cast<int64_t>(tree.getProperty("currentPosition", m_currentPosition));
            m_loopStart = static_cast<int64_t>(tree.getProperty("loopStart", m_loopStart));
            m_loopEnd = static_cast<int64_t>(tree.getProperty("loopEnd", m_loopEnd));
            m_looping = static_cast<bool>(tree.getProperty("looping", m_looping));
            
            sendChangeMessage();
        }
    }
}

void Project::audioProcessorChanged(juce::AudioProcessor* /*processor*/,
                                      const juce::AudioProcessor::ChangeDetails& /*details*/)
{
    sendChangeMessage();
}

bool Project::save()
{
    if (!m_file.exists())
        return false;
    
    juce::MemoryBlock data;
    getStateInformation(data);
    
    if (m_file.replaceWithData(data.getData(), data.getSize()))
    {
        sendChangeMessage();
        return true;
    }
    
    return false;
}

bool Project::saveAs(const juce::File& file)
{
    m_file = file;
    return save();
}

bool Project::load(const juce::File& file)
{
    if (!file.existsAsFile())
        return false;
    
    juce::MemoryBlock data;
    if (file.loadFileAsData(data))
    {
        setStateInformation(data.getData(), static_cast<int>(data.getSize()));
        m_file = file;
        sendChangeMessage();
        return true;
    }
    
    return false;
}

}
