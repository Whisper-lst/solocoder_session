#pragma once

#include "ms/Core.h"
#include "ms/Track.h"
#include <juce_gui_basics/juce_gui_basics.h>
#include <memory>

namespace ms {
namespace gui {

class MixerChannel : public juce::Component,
                      public juce::Button::Listener,
                      public juce::Slider::Listener
{
public:
    MixerChannel(std::shared_ptr<Track> track = nullptr);
    ~MixerChannel() override;
    
    void setTrack(std::shared_ptr<Track> track);
    std::shared_ptr<Track> getTrack() const { return m_track; }
    
    void resized() override;
    void paint(juce::Graphics& g) override;
    
    void buttonClicked(juce::Button* button) override;
    void sliderValueChanged(juce::Slider* slider) override;
    
    void updateFromTrack();
    
private:
    std::shared_ptr<Track> m_track;
    
    std::unique_ptr<juce::Label> m_nameLabel;
    std::unique_ptr<juce::Slider> m_volumeSlider;
    std::unique_ptr<juce::Slider> m_panSlider;
    std::unique_ptr<juce::TextButton> m_muteButton;
    std::unique_ptr<juce::TextButton> m_soloButton;
    
    JUCE_DECLARE_NON_COPYABLE_WITH_LEAK_DETECTOR(MixerChannel)
};

class MixerPanel : public juce::Component,
                    public juce::ChangeListener
{
public:
    MixerPanel(std::shared_ptr<Project> project = nullptr);
    ~MixerPanel() override;
    
    void setProject(std::shared_ptr<Project> project);
    std::shared_ptr<Project> getProject() const { return m_project; }
    
    void resized() override;
    void paint(juce::Graphics& g) override;
    
    void changeListenerCallback(juce::ChangeBroadcaster* source) override;
    
    void updateChannels();
    
private:
    std::shared_ptr<Project> m_project;
    
    std::vector<std::unique_ptr<MixerChannel>> m_channels;
    std::unique_ptr<MixerChannel> m_masterChannel;
    
    int m_channelWidth = 80;
    int m_channelSpacing = 5;
    
    JUCE_DECLARE_NON_COPYABLE_WITH_LEAK_DETECTOR(MixerPanel)
};

}
}
