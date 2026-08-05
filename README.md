# Jarvis Assistant

Jarvis Assistant is a Windows desktop voice assistant built with Python and Tkinter. It provides a simple GUI for starting voice control, speaking responses, opening common applications, searching the web, checking the time or date, and launching Spotify searches.

## Features

- Voice-driven command handling with a desktop GUI
- Text-to-speech responses
- Microphone or keyboard input support
- App launcher for configured Windows applications
- Quick actions for Google search, Spotify search, time, date, greetings, jokes, and exit
- Configurable assistant name, wake word, app paths, and voice settings

## Requirements

- Windows
- Python 3
- Tkinter
- `speech_recognition`
- `pyttsx3`
- `sounddevice`
- `numpy`
- `pywin32`

## Setup

1. Install the Python dependencies used by the assistant.
2. Update [config.json](config.json) with the application paths and voice settings for your machine.
3. Make sure any apps you want to launch are installed at the paths defined in the config.

## Run

Start the application from the project root:

```bash
python main.py
```

Click **START ASSISTANT** in the window to enable voice control.

## Configuration

The main settings live in [config.json](config.json):

- `assistant_name` controls the display name used by the app
- `wake_word` defines the trigger word for commands
- `applications` maps spoken app names to executable paths
- `voice_settings` controls speech rate and volume

Example supported app commands include:

- open chrome
- open vscode
- open spotify
- open brave
- open notepad
- open calculator
- open explorer

## Project Structure

- [main.py](main.py) - Tkinter GUI and application entry point
- [command_handler.py](command_handler.py) - Natural language command routing
- [voice_engine.py](voice_engine.py) - Speech recognition and text-to-speech
- [app_control.py](app_control.py) - Application launching helpers
- [config.json](config.json) - Assistant and app configuration

## Notes

- App launching is Windows-specific and uses local executable paths.
- Voice features depend on the required audio and speech packages being installed correctly.
