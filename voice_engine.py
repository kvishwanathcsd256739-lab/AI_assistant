"""
voice_engine.py
===============
Handles all voice input (microphone → text) and voice output (text → speech).
Uses 'speech_recognition' for transcribing and 'pyttsx3' for speaking.

Uses 'sounddevice' and 'numpy' to capture audio from the microphone,
bypassing the need for PyAudio on Windows (especially Python 3.14).
Supports a GUI status callback for real-time status updates.
"""

import sys
import os

# ──────────────────────────────────────────────
# System Path Injection & pywin32 Bootstrap
# ──────────────────────────────────────────────
executable_dir = os.path.dirname(sys.executable)
site_packages_path = os.path.join(executable_dir, "Lib", "site-packages")
if os.path.exists(site_packages_path):
    if site_packages_path not in sys.path:
        sys.path.insert(0, site_packages_path)
    
    # Add pywin32 directories to sys.path
    win32_path = os.path.join(site_packages_path, "win32")
    win32_lib_path = os.path.join(site_packages_path, "win32", "lib")
    if win32_path not in sys.path:
        sys.path.append(win32_path)
    if win32_lib_path not in sys.path:
        sys.path.append(win32_lib_path)
        
    # Bootstrap pywin32 configuration
    try:
        import pywin32_bootstrap
    except ImportError:
        pass

import json
import speech_recognition as sr
import pyttsx3

_MIC_AVAILABLE = False
_TTS_AVAILABLE = False
_status_callback = None  # GUI callback: func(status_name, detail_text)

# Try importing sounddevice and numpy for PyAudio-free recording
try:
    import sounddevice as sd
    import numpy as np
    _MIC_AVAILABLE = True
except ImportError:
    _MIC_AVAILABLE = False

try:
    _engine = pyttsx3.init()
    _TTS_AVAILABLE = True
except Exception:
    _engine = None
    _TTS_AVAILABLE = False


# ──────────────────────────────────────────────
# Load settings
# ──────────────────────────────────────────────

def _load_voice_settings():
    """Load speech rate and volume from config.json."""
    config_path = os.path.join(os.path.dirname(__file__), "config.json")
    try:
        with open(config_path, "r") as f:
            config = json.load(f)
        return config.get("voice_settings", {})
    except (FileNotFoundError, json.JSONDecodeError):
        return {"rate": 175, "volume": 1.0}


# Initialize TTS Engine Settings
if _TTS_AVAILABLE and _engine:
    try:
        _settings = _load_voice_settings()
        _engine.setProperty("rate", _settings.get("rate", 175))
        _engine.setProperty("volume", _settings.get("volume", 1.0))
        _voices = _engine.getProperty("voices")
        if _voices:
            _engine.setProperty("voice", _voices[0].id)
    except Exception:
        _engine = None


# Print status banner
print()
print("  +------------------------------------------------------+")
if _MIC_AVAILABLE:
    print("  |      Voice Control is ACTIVE (using sounddevice)     |")
else:
    print("  |   sounddevice/numpy not found - using KEYBOARD mode  |")
print("  +------------------------------------------------------+")
print()


# ──────────────────────────────────────────────
# Callback Configuration
# ──────────────────────────────────────────────

def set_status_callback(callback):
    """Set the callback function for GUI status updates."""
    global _status_callback
    _status_callback = callback


def _update_status(status, detail=""):
    """Trigger the status callback if registered."""
    if _status_callback:
        _status_callback(status, detail)


# ──────────────────────────────────────────────
# Public API
# ──────────────────────────────────────────────

def speak(text: str) -> None:
    """Convert text to speech, prints it, and updates GUI status."""
    print(f"  🔊 Jarvis: {text}")
    _update_status("Speaking", text)
    
    if _TTS_AVAILABLE and _engine:
        try:
            _engine.say(text)
            _engine.runAndWait()
        except Exception as e:
            print(f"  [Debug] TTS engine error during playback: {e}")
    
    _update_status("Idle")


def listen() -> str:
    """Listen for commands. Uses microphone if active, else falls back to keyboard."""
    if _MIC_AVAILABLE:
        return _listen_sounddevice()
    else:
        return _listen_keyboard()


# ──────────────────────────────────────────────
# Microphone implementation (sounddevice + numpy)
# ──────────────────────────────────────────────

def _listen_sounddevice() -> str:
    """
    Record audio using sounddevice and transcribe it with speech_recognition.
    Features dynamic ambient noise thresholding and speech timeout.
    """
    sample_rate = 16000
    chunk_size = 1024
    
    _update_status("Listening", "Adjusting for noise...")
    
    # 1. Adjust for ambient noise (0.3 seconds sample)
    rms_values = []
    try:
        with sd.InputStream(samplerate=sample_rate, channels=1, dtype='int16', blocksize=chunk_size) as stream:
            for _ in range(5):
                data, _ = stream.read(chunk_size)
                rms = np.sqrt(np.mean(data.astype(np.float32)**2))
                rms_values.append(rms)
        avg_rms = np.mean(rms_values) if rms_values else 10.0
        threshold = max(avg_rms * 2.2, 250.0)
    except Exception as e:
        print(f"  ⚠️ Microphone access error: {e}")
        print("  Switching to keyboard input fallback...")
        return _listen_keyboard()

    _update_status("Listening", "Listening for speech...")
    print("\n  🎤 Listening...")
    
    audio_frames = []
    is_speaking = False
    silence_chunks = 0
    max_silence_chunks = int(1.5 * sample_rate / chunk_size)
    max_wait_chunks = int(4.0 * sample_rate / chunk_size)

    try:
        with sd.InputStream(samplerate=sample_rate, channels=1, dtype='int16', blocksize=chunk_size) as stream:
            for chunk_idx in range(int(12 * sample_rate / chunk_size)):
                data, _ = stream.read(chunk_size)
                audio_frames.append(data.tobytes())
                
                rms = np.sqrt(np.mean(data.astype(np.float32)**2))
                
                if not is_speaking:
                    if rms > threshold:
                        is_speaking = True
                        _update_status("Listening", "Speech detected...")
                        print("  [Debug] Voice activity detected...")
                    elif chunk_idx > max_wait_chunks:
                        break
                else:
                    if rms < threshold:
                        silence_chunks += 1
                        if silence_chunks >= max_silence_chunks:
                            break
                    else:
                        silence_chunks = 0
    except Exception as e:
        print(f"  ❌ Recording error: {e}")
        _update_status("Idle", f"Recording error: {e}")
        return ""

    if not is_speaking or not audio_frames:
        print("  [Debug] No speech heard during timeout.")
        _update_status("Idle")
        return ""

    # Convert raw frame bytes to SpeechRecognition AudioData
    raw_data = b"".join(audio_frames)
    recognizer = sr.Recognizer()
    audio_data = sr.AudioData(raw_data, sample_rate, 2)

    try:
        _update_status("Listening", "Transcribing speech...")
        print("  [Debug] Transcribing audio with Google Speech Recognition...")
        text = recognizer.recognize_google(audio_data)
        print(f"  [Debug] Speech Recognized: '{text}'")
        
        # Send recognized command to GUI
        _update_status("Command", text)
        return text.lower()
    except sr.UnknownValueError:
        print("  [Debug] Recognition failed: Speech could not be understood.")
        _update_status("Idle", "Could not understand audio")
        return ""
    except sr.RequestError as e:
        print(f"  [Debug] Recognition error: Google API unavailable ({e})")
        _update_status("Idle", "API offline")
        speak("Sorry, my speech recognition service is unavailable right now.")
        return ""


# ──────────────────────────────────────────────
# Keyboard fallback
# ──────────────────────────────────────────────

def _listen_keyboard() -> str:
    """Fallback text input when microphone is unavailable."""
    _update_status("Listening", "Waiting for keyboard input...")
    try:
        text = input("\n  ⌨️  You > ").strip()
        print(f"  [Debug] Typed command: '{text}'")
        if text:
            _update_status("Command", text)
        return text.lower()
    except (EOFError, KeyboardInterrupt):
        _update_status("Idle")
        return ""
