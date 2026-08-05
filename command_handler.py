"""
command_handler.py
==================
Routes voice commands to the correct action using simple keyword matching.
Supports: opening apps, playing Spotify Web, telling time, Google search, listing apps, and exiting.
"""

import webbrowser
import urllib.parse
from datetime import datetime

from voice_engine import speak
from app_control import open_application, list_available_apps


# ──────────────────────────────────────────────
# Public API
# ──────────────────────────────────────────────

def handle_command(command: str) -> bool:
    """
    Parse and execute a voice command. Matches keywords flexibly.

    Parameters
    ----------
    command : str
        The recognized voice command in lowercase.

    Returns
    -------
    bool
        False if the user asked to exit (so the main loop can stop).
        True for all other commands (keep running).
    """
    # Guard: empty or whitespace-only input
    if not command or not command.strip():
        return True

    print(f"  [Debug] Routing command: '{command}'")

    # ── EXIT ──────────────────────────────────
    if _matches(command, ["exit", "quit", "stop", "goodbye", "bye", "shut down"]):
        speak("Goodbye! System shutting down. Have a wonderful day!")
        return False                       # Signal the main loop to stop

    # ── TELL TIME ─────────────────────────────
    if _matches(command, ["time", "what time", "current time", "what's the time"]):
        _tell_time()
        return True

    # ── TELL DATE ─────────────────────────────
    if _matches(command, ["date", "what date", "today's date", "what's the date"]):
        _tell_date()
        return True

    # ── GOOGLE SEARCH ─────────────────────────
    if _matches(command, ["search", "google", "look up", "search for"]):
        _google_search(command)
        return True

    # ── PLAY SPOTIFY WEB ──────────────────────
    if "play" in command:
        # Extract song name
        song = command
        for word in ["play", "on spotify", "in spotify", "spotify", "music", "song"]:
            song = song.replace(word, "")
        song = song.strip()
        _play_spotify(song)
        return True

    # ── OPEN APPLICATION ──────────────────────
    if "open" in command or "launch" in command:
        open_application(command)
        return True

    # ── LIST AVAILABLE APPS ───────────────────
    if _matches(command, ["list apps", "what apps", "available apps", "which apps"]):
        _list_apps()
        return True

    # ── GREETINGS ─────────────────────────────
    if _matches(command, ["hello", "hi", "hey", "greetings"]):
        speak("Hello there! I'm Jarvis, your virtual assistant. How can I help you today?")
        return True

    # ── HOW ARE YOU ───────────────────────────
    if _matches(command, ["how are you", "how do you do"]):
        speak("I'm doing great, functioning at absolute peak performance! Thanks for checking in. How are things on your end?")
        return True

    # ── WHO ARE YOU / WHAT IS YOUR NAME ───────
    if _matches(command, ["who are you", "what is your name", "tell me about yourself"]):
        speak("I am Jarvis, your custom, voice-activated desktop assistant. I can open applications, run searches, check the time, and chat with you.")
        return True

    # ── WHO CREATED YOU ───────────────────────
    if _matches(command, ["who created you", "who made you", "who is your creator"]):
        speak("I was created by a brilliant Python developer to help make computer control easy and fun.")
        return True

    # ── JOKES ─────────────────────────────────
    if _matches(command, ["joke", "tell me a joke", "make me laugh"]):
        speak("Why did the programmer quit their job? Because they didn't get arrays! Get it? A raise.")
        return True

    # ── WHAT CAN YOU DO ───────────────────────
    if _matches(command, ["what can you do", "help me", "commands"]):
        speak("I can open desktop apps like Chrome, Spotify, or VS Code, search the web, tell you the time and date, or just chat. Try saying 'open spotify' or 'search python'.")
        return True

    # ── THANK YOU ─────────────────────────────
    if _matches(command, ["thank you", "thanks"]):
        speak("You are very welcome! Always happy to help.")
        return True

    # ── FALLBACK ──────────────────────────────
    speak("I'm not sure how to help with that. Try asking 'open chrome', 'what time is it', or 'tell me a joke'.")
    return True


# ──────────────────────────────────────────────
# Private command implementations
# ──────────────────────────────────────────────

def _matches(command: str, keywords: list) -> bool:
    """Return True if any keyword appears in the command string."""
    return any(kw in command for kw in keywords)


def _tell_time():
    """Speak the current local time."""
    now = datetime.now()
    time_str = now.strftime("%I:%M %p")    # e.g. "07:22 PM"
    speak(f"It is currently {time_str}.")


def _tell_date():
    """Speak today's date."""
    now = datetime.now()
    date_str = now.strftime("%A, %B %d, %Y")   # e.g. "Tuesday, June 3, 2026"
    speak(f"Today is {date_str}.")


def _google_search(command: str):
    """
    Extract the search query from the command and open it in the browser.
    Strips common prefixes like 'search for', 'google', 'look up'.
    """
    # Remove common trigger words to isolate the actual query
    query = command
    for prefix in ["search for", "search", "google", "look up"]:
        query = query.replace(prefix, "")
    query = query.strip()

    if not query:
        speak("What would you like me to search for?")
        return

    url = f"https://www.google.com/search?q={query}"
    speak(f"Searching Google for {query}.")
    webbrowser.open(url)


def _play_spotify(song: str):
    """Launch Spotify Web search page in the browser."""
    if not song:
        speak("What song would you like me to play?")
        return

    encoded_song = urllib.parse.quote(song)
    web_url = f"https://open.spotify.com/search/{encoded_song}"
    speak(f"Certainly, opening Spotify Web to search for {song}.")
    webbrowser.open(web_url)


def _list_apps():
    """Read out the available application keywords."""
    apps = list_available_apps()
    if apps:
        app_list = ", ".join(apps)
        speak(f"You can ask me to open: {app_list}.")
    else:
        speak("No applications are configured. Please add some to config.json.")
