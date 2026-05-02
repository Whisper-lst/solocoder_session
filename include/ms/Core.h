#pragma once

#include <juce_audio_processors/juce_audio_processors.h>
#include <juce_audio_devices/juce_audio_devices.h>
#include <juce_audio_formats/juce_audio_formats.h>
#include <juce_audio_basics/juce_audio_basics.h>
#include <juce_gui_basics/juce_gui_basics.h>
#include <juce_gui_extra/juce_gui_extra.h>
#include <memory>
#include <vector>
#include <string>

namespace ms {

using SampleType = float;
using AudioBuffer = juce::AudioBuffer<SampleType>;
using MidiBuffer = juce::MidiBuffer;

constexpr int DEFAULT_SAMPLE_RATE = 44100;
constexpr int DEFAULT_BLOCK_SIZE = 512;
constexpr int DEFAULT_NUM_CHANNELS = 2;

enum class PluginType {
    Instrument,
    Effect,
    Utility
};

struct PluginInfo {
    std::string name;
    std::string identifier;
    PluginType type;
    juce::StringArray supportedFormats;
};

struct AudioFileInfo {
    std::string filePath;
    std::string fileName;
    int sampleRate;
    int numChannels;
    double duration;
    int numSamples;
};

struct Clip {
    int64_t startTime;
    int64_t duration;
    int64_t offset;
    double gain;
    double pan;
    bool muted;
    bool solo;
};

struct TimeSignature {
    int beatsPerBar;
    int beatValue;
    
    TimeSignature(int beats = 4, int value = 4) 
        : beatsPerBar(beats), beatValue(value) {}
};

struct AudioSettings {
    int sampleRate = DEFAULT_SAMPLE_RATE;
    int blockSize = DEFAULT_BLOCK_SIZE;
    int numInputChannels = 2;
    int numOutputChannels = 2;
    std::string audioDeviceType;
    std::string audioDeviceName;
};

}
