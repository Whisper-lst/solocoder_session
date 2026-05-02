#include "ms/gui/MixerPanel.h"
#include "ms/Project.h"
#include <juce_core/juce_core.h>

namespace ms {
namespace gui {

MixerChannel::MixerChannel(std::shared_ptr<Track> track)
    : m_track(track)
{
    m_nameLabel = std::make_unique<juce::Label>("Name", track ? track->getName() : "");
    m_nameLabel->setJustificationType(juce::Justification::centred);
    addAndMakeVisible(m_nameLabel.get());
    
    m_volumeSlider = std::make_unique<juce::Slider>(juce::Slider::LinearVertical,
                                                       juce::Slider::TextBoxBelow);
    m_volumeSlider->setRange(0.0, 2.0, 0.01);
    m_volumeSlider->setValue(track ? track->getVolume() : 1.0);
    m_volumeSlider->addListener(this);
    addAndMakeVisible(m_volumeSlider.get());
    
    m_panSlider = std::make_unique<juce::Slider>(juce::Slider::LinearHorizontal,
                                                   juce::Slider::TextBoxBelow);
    m_panSlider->setRange(-1.0, 1.0, 0.01);
    m_panSlider->setValue(track ? track->getPan() : 0.0);
    m_panSlider->addListener(this);
    addAndMakeVisible(m_panSlider.get());
    
    m_muteButton = std::make_unique<juce::TextButton>("M");
    m_muteButton->setToggleState(track ? track->isMuted() : false,
                                  juce::dontSendNotification);
    m_muteButton->setClickingTogglesState(true);
    m_muteButton->addListener(this);
    addAndMakeVisible(m_muteButton.get());
    
    m_soloButton = std::make_unique<juce::TextButton>("S");
    m_soloButton->setToggleState(track ? track->isSolo() : false,
                                  juce::dontSendNotification);
    m_soloButton->setClickingTogglesState(true);
    m_soloButton->addListener(this);
    addAndMakeVisible(m_soloButton.get());
}

MixerChannel::~MixerChannel()
{
}

void MixerChannel::setTrack(std::shared_ptr<Track> track)
{
    m_track = track;
    updateFromTrack();
}

void MixerChannel::resized()
{
    auto area = getLocalBounds();
    
    m_nameLabel->setBounds(area.removeFromTop(20));
    
    auto buttonArea = area.removeFromTop(30);
    m_muteButton->setBounds(buttonArea.removeFromLeft(buttonArea.getWidth() / 2).reduced(2));
    m_soloButton->setBounds(buttonArea.reduced(2));
    
    m_panSlider->setBounds(area.removeFromBottom(40));
    
    m_volumeSlider->setBounds(area.reduced(5));
}

void MixerChannel::paint(juce::Graphics& g)
{
    g.fillAll(getLookAndFeel().findColour(juce::ResizableWindow::backgroundColourId)
                  .withAlpha(0.5f));
    
    g.setColour(juce::Colours::white.withAlpha(0.2f));
    g.drawRect(getLocalBounds(), 1);
    
    if (m_track && m_track->isMuted())
    {
        g.fillAll(juce::Colours::red.withAlpha(0.2f));
    }
}

void MixerChannel::buttonClicked(juce::Button* button)
{
    if (!m_track)
        return;
    
    if (button == m_muteButton.get())
    {
        m_track->setMuted(m_muteButton->getToggleState());
    }
    else if (button == m_soloButton.get())
    {
        m_track->setSolo(m_soloButton->getToggleState());
    }
    
    repaint();
}

void MixerChannel::sliderValueChanged(juce::Slider* slider)
{
    if (!m_track)
        return;
    
    if (slider == m_volumeSlider.get())
    {
        m_track->setVolume(static_cast<float>(slider->getValue()));
    }
    else if (slider == m_panSlider.get())
    {
        m_track->setPan(static_cast<float>(slider->getValue()));
    }
}

void MixerChannel::updateFromTrack()
{
    if (m_track)
    {
        m_nameLabel->setText(m_track->getName(), juce::dontSendNotification);
        m_volumeSlider->setValue(m_track->getVolume(), juce::dontSendNotification);
        m_panSlider->setValue(m_track->getPan(), juce::dontSendNotification);
        m_muteButton->setToggleState(m_track->isMuted(), juce::dontSendNotification);
        m_soloButton->setToggleState(m_track->isSolo(), juce::dontSendNotification);
    }
    else
    {
        m_nameLabel->setText("", juce::dontSendNotification);
        m_volumeSlider->setValue(1.0, juce::dontSendNotification);
        m_panSlider->setValue(0.0, juce::dontSendNotification);
        m_muteButton->setToggleState(false, juce::dontSendNotification);
        m_soloButton->setToggleState(false, juce::dontSendNotification);
    }
    
    repaint();
}

// ============================================================

MixerPanel::MixerPanel(std::shared_ptr<Project> project)
    : m_project(project)
{
    if (m_project)
        m_project->addChangeListener(this);
    
    updateChannels();
}

MixerPanel::~MixerPanel()
{
    if (m_project)
        m_project->removeChangeListener(this);
}

void MixerPanel::setProject(std::shared_ptr<Project> project)
{
    if (m_project)
        m_project->removeChangeListener(this);
    
    m_project = project;
    
    if (m_project)
        m_project->addChangeListener(this);
    
    updateChannels();
}

void MixerPanel::resized()
{
    auto area = getLocalBounds();
    
    int totalWidth = area.getWidth();
    int numChannels = static_cast<int>(m_channels.size());
    
    if (m_project)
    {
        int channelWidth = m_channelWidth;
        int totalSpacing = (numChannels + 1) * m_channelSpacing;
        
        if (numChannels > 0)
        {
            int availableWidth = totalWidth - totalSpacing - m_channelWidth;
            channelWidth = availableWidth / numChannels;
            channelWidth = std::max(channelWidth, 60);
        }
        
        int x = m_channelSpacing;
        for (const auto& channel : m_channels)
        {
            channel->setBounds(x, 10, channelWidth, area.getHeight() - 20);
            x += channelWidth + m_channelSpacing;
        }
        
        if (m_masterChannel)
        {
            m_masterChannel->setBounds(totalWidth - m_channelWidth - m_channelSpacing,
                                        10, m_channelWidth, area.getHeight() - 20);
        }
    }
}

void MixerPanel::paint(juce::Graphics& g)
{
    g.fillAll(getLookAndFeel().findColour(juce::ResizableWindow::backgroundColourId));
}

void MixerPanel::changeListenerCallback(juce::ChangeBroadcaster* /*source*/)
{
    updateChannels();
}

void MixerPanel::updateChannels()
{
    m_channels.clear();
    m_masterChannel.reset();
    
    if (!m_project)
        return;
    
    for (int i = 0; i < m_project->getNumTracks(); ++i)
    {
        auto channel = std::make_unique<MixerChannel>(m_project->getTrack(i));
        addAndMakeVisible(channel.get());
        m_channels.push_back(std::move(channel));
    }
    
    auto masterTrack = m_project->getMasterTrack();
    if (masterTrack)
    {
        m_masterChannel = std::make_unique<MixerChannel>(masterTrack);
        addAndMakeVisible(m_masterChannel.get());
    }
    
    resized();
}

}
}
