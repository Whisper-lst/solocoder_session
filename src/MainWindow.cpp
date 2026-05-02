#include "ms/MainWindow.h"
#include "ms/AudioEngine.h"
#include "ms/PluginManager.h"
#include <juce_core/juce_core.h>

namespace ms {

namespace {

class MenuBarModel : public juce::MenuBarModel
{
public:
    MenuBarModel(MainWindow& owner) : m_owner(owner) {}
    
    juce::StringArray getMenuBarNames() override
    {
        return { "File", "Edit", "Track", "Playback", "Plugins", "Help" };
    }
    
    juce::PopupMenu getMenuForIndex(int menuIndex, const juce::String& /*menuName*/) override
    {
        juce::PopupMenu menu;
        
        switch (menuIndex)
        {
            case 0:
                menu.addCommandItem(&m_owner.getCommandManager(), MainWindow::newProject);
                menu.addCommandItem(&m_owner.getCommandManager(), MainWindow::openProject);
                menu.addSeparator();
                menu.addCommandItem(&m_owner.getCommandManager(), MainWindow::saveProject);
                menu.addCommandItem(&m_owner.getCommandManager(), MainWindow::saveProjectAs);
                menu.addSeparator();
                menu.addCommandItem(&m_owner.getCommandManager(), MainWindow::exportAudio);
                menu.addCommandItem(&m_owner.getCommandManager(), MainWindow::importAudio);
                menu.addCommandItem(&m_owner.getCommandManager(), MainWindow::importMidi);
                menu.addSeparator();
                menu.addCommandItem(&m_owner.getCommandManager(), MainWindow::quitApplication);
                break;
                
            case 1:
                menu.addCommandItem(&m_owner.getCommandManager(), MainWindow::undo);
                menu.addCommandItem(&m_owner.getCommandManager(), MainWindow::redo);
                menu.addSeparator();
                menu.addCommandItem(&m_owner.getCommandManager(), MainWindow::cut);
                menu.addCommandItem(&m_owner.getCommandManager(), MainWindow::copy);
                menu.addCommandItem(&m_owner.getCommandManager(), MainWindow::paste);
                menu.addSeparator();
                menu.addCommandItem(&m_owner.getCommandManager(), MainWindow::selectAll);
                menu.addCommandItem(&m_owner.getCommandManager(), MainWindow::deleteSelection);
                menu.addCommandItem(&m_owner.getCommandManager(), MainWindow::duplicateSelection);
                break;
                
            case 2:
                menu.addCommandItem(&m_owner.getCommandManager(), MainWindow::addAudioTrack);
                menu.addCommandItem(&m_owner.getCommandManager(), MainWindow::addInstrumentTrack);
                menu.addSeparator();
                menu.addCommandItem(&m_owner.getCommandManager(), MainWindow::removeTrack);
                break;
                
            case 3:
                menu.addCommandItem(&m_owner.getCommandManager(), MainWindow::play);
                menu.addCommandItem(&m_owner.getCommandManager(), MainWindow::stop);
                menu.addCommandItem(&m_owner.getCommandManager(), MainWindow::record);
                menu.addSeparator();
                menu.addCommandItem(&m_owner.getCommandManager(), MainWindow::toggleLoop);
                menu.addCommandItem(&m_owner.getCommandManager(), MainWindow::setMetronome);
                break;
                
            case 4:
                menu.addCommandItem(&m_owner.getCommandManager(), MainWindow::showPluginManager);
                break;
                
            case 5:
                menu.addCommandItem(&m_owner.getCommandManager(), MainWindow::openSettings);
                menu.addSeparator();
                menu.addCommandItem(&m_owner.getCommandManager(), MainWindow::openAbout);
                break;
        }
        
        return menu;
    }
    
    void menuItemSelected(int /*menuItemID*/, int /*topLevelMenuIndex*/) override {}
    
private:
    MainWindow& m_owner;
};

}

MainWindow::MainWindow(const juce::String& name)
    : DocumentWindow(name,
                     juce::Desktop::getInstance().getDefaultLookAndFeel()
                         .findColour(juce::ResizableWindow::backgroundColourId),
                     DocumentWindow::allButtons)
{
    setUsingNativeTitleBar(true);
    setResizable(true, true);
    setResizeLimits(800, 600, 10000, 10000);
    
    m_project = std::make_shared<Project>();
    
    createMenuBar();
    createToolBar();
    setupKeyBindings();
    
    auto& engine = AudioEngine::getInstance();
    engine.addChangeListener(this);
    engine.initialize();
    
    setSize(1200, 800);
    centreWithSize(getWidth(), getHeight());
    setVisible(true);
    
    DBG("MainWindow created");
}

MainWindow::~MainWindow()
{
    auto& engine = AudioEngine::getInstance();
    engine.removeChangeListener(this);
    engine.shutdown();
    
    setMenuBar(nullptr);
    
    DBG("MainWindow destroyed");
}

void MainWindow::closeButtonPressed()
{
    juce::JUCEApplication::getInstance()->systemRequestedQuit();
}

void MainWindow::changeListenerCallback(juce::ChangeBroadcaster* /*source*/)
{
}

juce::ApplicationCommandTarget* MainWindow::getNextCommandTarget()
{
    return nullptr;
}

void MainWindow::getAllCommands(juce::Array<juce::CommandID>& commands)
{
    commands.add(newProject);
    commands.add(openProject);
    commands.add(saveProject);
    commands.add(saveProjectAs);
    commands.add(exportAudio);
    commands.add(importAudio);
    commands.add(importMidi);
    commands.add(undo);
    commands.add(redo);
    commands.add(cut);
    commands.add(copy);
    commands.add(paste);
    commands.add(selectAll);
    commands.add(deleteSelection);
    commands.add(duplicateSelection);
    commands.add(play);
    commands.add(stop);
    commands.add(record);
    commands.add(toggleLoop);
    commands.add(setMetronome);
    commands.add(openSettings);
    commands.add(showPluginManager);
    commands.add(addAudioTrack);
    commands.add(addInstrumentTrack);
    commands.add(removeTrack);
    commands.add(openAbout);
    commands.add(quitApplication);
}

void MainWindow::getCommandInfo(juce::CommandID commandID,
                                  juce::ApplicationCommandInfo& result)
{
    switch (commandID)
    {
        case newProject:
            result.setInfo("New Project", "Create a new project", "File", 0);
            result.addDefaultKeypress('n', juce::ModifierKeys::ctrlModifier);
            break;
            
        case openProject:
            result.setInfo("Open Project...", "Open an existing project", "File", 0);
            result.addDefaultKeypress('o', juce::ModifierKeys::ctrlModifier);
            break;
            
        case saveProject:
            result.setInfo("Save", "Save the current project", "File", 0);
            result.addDefaultKeypress('s', juce::ModifierKeys::ctrlModifier);
            break;
            
        case saveProjectAs:
            result.setInfo("Save As...", "Save the project with a new name", "File", 0);
            result.addDefaultKeypress('s', juce::ModifierKeys::ctrlModifier | juce::ModifierKeys::shiftModifier);
            break;
            
        case exportAudio:
            result.setInfo("Export Audio...", "Export project as audio file", "File", 0);
            result.addDefaultKeypress('e', juce::ModifierKeys::ctrlModifier | juce::ModifierKeys::shiftModifier);
            break;
            
        case importAudio:
            result.setInfo("Import Audio...", "Import audio file", "File", 0);
            result.addDefaultKeypress('i', juce::ModifierKeys::ctrlModifier | juce::ModifierKeys::shiftModifier);
            break;
            
        case importMidi:
            result.setInfo("Import MIDI...", "Import MIDI file", "File", 0);
            break;
            
        case quitApplication:
            result.setInfo("Quit", "Quit the application", "File", 0);
            result.addDefaultKeypress('q', juce::ModifierKeys::ctrlModifier);
            break;
            
        case undo:
            result.setInfo("Undo", "Undo last action", "Edit", 0);
            result.addDefaultKeypress('z', juce::ModifierKeys::ctrlModifier);
            break;
            
        case redo:
            result.setInfo("Redo", "Redo last undone action", "Edit", 0);
            result.addDefaultKeypress('z', juce::ModifierKeys::ctrlModifier | juce::ModifierKeys::shiftModifier);
            break;
            
        case cut:
            result.setInfo("Cut", "Cut selection", "Edit", 0);
            result.addDefaultKeypress('x', juce::ModifierKeys::ctrlModifier);
            break;
            
        case copy:
            result.setInfo("Copy", "Copy selection", "Edit", 0);
            result.addDefaultKeypress('c', juce::ModifierKeys::ctrlModifier);
            break;
            
        case paste:
            result.setInfo("Paste", "Paste from clipboard", "Edit", 0);
            result.addDefaultKeypress('v', juce::ModifierKeys::ctrlModifier);
            break;
            
        case selectAll:
            result.setInfo("Select All", "Select all items", "Edit", 0);
            result.addDefaultKeypress('a', juce::ModifierKeys::ctrlModifier);
            break;
            
        case deleteSelection:
            result.setInfo("Delete", "Delete selected items", "Edit", 0);
            result.addDefaultKeypress(juce::KeyPress::deleteKey, 0);
            break;
            
        case duplicateSelection:
            result.setInfo("Duplicate", "Duplicate selected items", "Edit", 0);
            result.addDefaultKeypress('d', juce::ModifierKeys::ctrlModifier);
            break;
            
        case play:
            result.setInfo("Play/Stop", "Start or stop playback", "Playback", 0);
            result.addDefaultKeypress(juce::KeyPress::spaceKey, 0);
            break;
            
        case stop:
            result.setInfo("Stop", "Stop playback", "Playback", 0);
            result.addDefaultKeypress(juce::KeyPress::escapeKey, 0);
            break;
            
        case record:
            result.setInfo("Record", "Toggle recording", "Playback", 0);
            result.addDefaultKeypress('r', juce::ModifierKeys::ctrlModifier);
            break;
            
        case toggleLoop:
            result.setInfo("Loop", "Toggle loop mode", "Playback", 0);
            result.addDefaultKeypress('l', juce::ModifierKeys::ctrlModifier);
            break;
            
        case setMetronome:
            result.setInfo("Metronome", "Toggle metronome", "Playback", 0);
            result.addDefaultKeypress('m', juce::ModifierKeys::ctrlModifier);
            break;
            
        case openSettings:
            result.setInfo("Settings...", "Open settings dialog", "Help", 0);
            result.addDefaultKeypress(',', juce::ModifierKeys::ctrlModifier);
            break;
            
        case showPluginManager:
            result.setInfo("Plugin Manager...", "Open plugin manager", "Plugins", 0);
            break;
            
        case addAudioTrack:
            result.setInfo("Add Audio Track", "Add a new audio track", "Track", 0);
            result.addDefaultKeypress('t', juce::ModifierKeys::ctrlModifier);
            break;
            
        case addInstrumentTrack:
            result.setInfo("Add Instrument Track", "Add a new instrument track", "Track", 0);
            result.addDefaultKeypress('i', juce::ModifierKeys::ctrlModifier);
            break;
            
        case removeTrack:
            result.setInfo("Remove Track", "Remove selected track", "Track", 0);
            result.addDefaultKeypress(juce::KeyPress::backspaceKey, 0);
            break;
            
        case openAbout:
            result.setInfo("About", "About Music Studio", "Help", 0);
            break;
    }
}

bool MainWindow::perform(const InvocationInfo& info)
{
    switch (info.commandID)
    {
        case newProject:
            m_project = std::make_shared<Project>();
            return true;
            
        case openProject:
        {
            juce::FileChooser chooser("Open Project",
                                       juce::File::getSpecialLocation(juce::File::userDocumentsDirectory),
                                       "*.msproj");
            if (chooser.browseForFileToOpen())
            {
                return m_project->load(chooser.getResult());
            }
            return false;
        }
            
        case saveProject:
            if (m_project->getFile().exists())
            {
                return m_project->save();
            }
            else
            {
                return perform(InvocationInfo(saveProjectAs));
            }
            
        case saveProjectAs:
        {
            juce::FileChooser chooser("Save Project As",
                                       juce::File::getSpecialLocation(juce::File::userDocumentsDirectory)
                                           .getChildFile(m_project->getName() + ".msproj"),
                                       "*.msproj");
            if (chooser.browseForFileToSave(true))
            {
                return m_project->saveAs(chooser.getResult());
            }
            return false;
        }
            
        case quitApplication:
            closeButtonPressed();
            return true;
            
        case play:
        {
            auto& engine = AudioEngine::getInstance();
            if (engine.isRunning())
                engine.stop();
            else
                engine.start();
            return true;
        }
            
        case stop:
            AudioEngine::getInstance().stop();
            return true;
            
        case addAudioTrack:
            m_project->addTrack(Track::TrackType::Audio);
            return true;
            
        case addInstrumentTrack:
            m_project->addTrack(Track::TrackType::Instrument);
            return true;
            
        case showPluginManager:
            PluginManager::getInstance().scanDirectory(
                juce::File::getSpecialLocation(juce::File::commonApplicationsDirectory)
            );
            return true;
            
        case openAbout:
            juce::AlertWindow::showMessageBoxAsync(
                juce::AlertWindow::InfoIcon,
                "About Music Studio",
                "Music Studio v1.0.0\n"
                "A professional music production application.\n\n"
                "Powered by JUCE",
                "OK"
            );
            return true;
            
        default:
            return false;
    }
}

void MainWindow::createMenuBar()
{
    m_menuBar = std::make_unique<MenuBarModel>(*this);
    setMenuBar(m_menuBar.get());
}

void MainWindow::createToolBar()
{
}

void MainWindow::setupKeyBindings()
{
    m_commandManager.registerAllCommandsForTarget(this);
    addKeyListener(m_commandManager.getKeyMappings());
    setWantsKeyboardFocus(true);
}

}
