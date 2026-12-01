import json
import os
from pathlib import Path

CONFIG_DIR = Path.home() / ".config" / "keyclack"
CONFIG_FILE = CONFIG_DIR / "config.json"
SOUNDS_DIR = Path(__file__).parent / "sounds"

DEFAULT_PROFILES = {
    "cherrymx-blue": {
        "name": "Cherry MX Blue (ABS)",
        "badge": "Iconic Click",
        "description": "Nostalgic, loud tactile click & snap. The most iconic mechanical switch.",
        "icon": "⌨️"
    },
    "typewriter": {
        "name": "Vintage Typewriter",
        "badge": "Old Machine",
        "description": "Heavy mechanical typewriter feel with authentic metal strikes and carriage mechanics.",
        "icon": "📜"
    },
    "nk-creams": {
        "name": "NovelKeys Cream",
        "badge": "Enthusiast Thock",
        "description": "Linear POM switch beloved by enthusiasts. Deep, velvety, muted clack.",
        "icon": "🍦"
    },
    "cherrymx-black": {
        "name": "Cherry MX Black (ABS)",
        "badge": "Smooth Linear",
        "description": "Vintage heavy linear switch with solid, clean bottom-out clacks.",
        "icon": "🖤"
    },
    "click": {
        "name": "Classic Click",
        "badge": "Generic Baseline",
        "description": "Clean, crisp baseline click. No hype, just pure responsive feedback.",
        "icon": "🔘"
    },
    "osu": {
        "name": "Osu! Gaming Switch",
        "badge": "Niche Tactile",
        "description": "Ultra-crisp, snappy high-speed actuation tuned for rhythm gamers.",
        "icon": "🎯"
    },
    "akko-lavenders": {
        "name": "Akko CS Lavender",
        "badge": "Poppy Tactile",
        "description": "Crisp tactile bump with high-pitched pop and clean actuation.",
        "icon": "💜"
    },
    "kailh-box-white": {
        "name": "Kailh Box White",
        "badge": "Clickbar Crisp",
        "description": "Famous clickbar mechanism. Sharp, distinct double-click on press and reset.",
        "icon": "⚪"
    }
}

DEFAULT_CONFIG = {
    "app_name": "KeyClack",
    "enabled": True,
    "profile": "cherrymx-blue",
    "volume": 75,
    "pitch_variance": True
}

def load_config():
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE, "r") as f:
                data = json.load(f)
                config = DEFAULT_CONFIG.copy()
                config.update(data)
                # If old deleted profile was selected, fallback to cherrymx-blue
                if config.get("profile") not in DEFAULT_PROFILES:
                    config["profile"] = "cherrymx-blue"
                return config
        except Exception:
            pass
    return DEFAULT_CONFIG.copy()

def save_config(config):
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    try:
        with open(CONFIG_FILE, "w") as f:
            json.dump(config, f, indent=2)
    except Exception as e:
        print(f"Error saving config: {e}")
