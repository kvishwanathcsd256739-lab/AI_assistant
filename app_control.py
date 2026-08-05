"""
app_control.py
==============
Manages launching desktop applications.
Uses dynamic system launch (via Windows 'start' command) for absolute reliability,
and falls back to config.json absolute paths when necessary.
"""

import subprocess
import os
import json

from voice_engine import speak


# ──────────────────────────────────────────────
# Load application registry from config.json
# ──────────────────────────────────────────────

def _load_app_registry() -> dict:
    """
    Load the 'applications' section from config.json.

    Returns
    -------
    dict
        Mapping of keyword → {"name": ..., "path": ...}
    """
    config_path = os.path.join(os.path.dirname(__file__), "config.json")
    try:
        with open(config_path, "r") as f:
            config = json.load(f)
        return config.get("applications", {})
    except FileNotFoundError:
        print("  [Debug] config.json not found! Cannot load absolute fallback paths.")
        return {}
    except json.JSONDecodeError:
        print("  [Debug] config.json is malformed. Please fix the JSON syntax.")
        return {}


# Load once when the module is imported
_APP_REGISTRY = _load_app_registry()


# ──────────────────────────────────────────────
# Public API
# ──────────────────────────────────────────────

def open_application(command: str) -> bool:
    """
    Try to open a desktop application matching a keyword in the command.

    Parameters
    ----------
    command : str
        The full voice command (e.g. "open chrome").

    Returns
    -------
    bool
        True if an application was found and launched, False otherwise.
    """
    for keyword, app_info in _APP_REGISTRY.items():
        if keyword in command:
            app_name = app_info["name"]
            app_path = app_info["path"]
            return _launch(keyword, app_name, app_path)

    # If no keyword matched, try starting using the exact word after "open"
    words = command.split()
    if "open" in words:
        idx = words.index("open")
        if idx + 1 < len(words):
            target_app = words[idx + 1]
            return _launch(target_app, target_app.capitalize(), "")

    speak("Sorry, I don't know that application. You can add it to config.json.")
    return False


def list_available_apps() -> list:
    """Return a list of application keywords the user can say."""
    return list(_APP_REGISTRY.keys())


# ──────────────────────────────────────────────
# Internal helper
# ──────────────────────────────────────────────

def _launch(app_key: str, app_name: str, app_path: str) -> bool:
    """
    Launch an application by its registered system command,
    falling back to its absolute path configuration if necessary.
    """
    # Map friendly app keys to their standard Windows start target
    cmd_map = {
        "chrome": "chrome",
        "vscode": "code",
        "spotify": "spotify",
        "brave": "brave",
        "notepad": "notepad",
        "calculator": "calc",
        "explorer": "explorer"
    }
    
    start_cmd = cmd_map.get(app_key, app_key)
    
    # Method 1: Try starting using Windows shell execution (extremely reliable)
    try:
        print(f"  [Debug] Attempting dynamic launch: start {start_cmd}")
        # 'start' resolves program names via registered paths and the registry
        subprocess.Popen(f"start {start_cmd}", shell=True)
        speak(f"Certainly, opening {app_name} for you.")
        return True
    except Exception as e:
        print(f"  [Debug] Dynamic launch for '{start_cmd}' failed: {e}")

    # Method 2: Fallback to absolute file path if configured
    if app_path:
        try:
            if os.path.isabs(app_path) and not os.path.exists(app_path):
                print(f"  [Debug] Path does not exist: {app_path}")
            else:
                print(f"  [Debug] Attempting path launch: {app_path}")
                subprocess.Popen(
                    [app_path],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    shell=False
                )
                speak(f"Certainly, opening {app_name} for you.")
                return True
        except Exception as ex:
            print(f"  [Debug] Path launch for '{app_path}' failed: {ex}")

    speak(f"I'm sorry, I couldn't open {app_name}. Please verify it is installed.")
    return False
