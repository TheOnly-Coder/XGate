import json
import os
from game.constants import SETTINGS_FILE, SCREEN_WIDTH, SCREEN_HEIGHT


DEFAULT_SETTINGS = {
    "fullscreen": False,
    "window_width": SCREEN_WIDTH,
    "window_height": SCREEN_HEIGHT,
}


def get_settings_path():
    home = os.path.expanduser("~")
    return os.path.join(home, SETTINGS_FILE)


def load_settings():
    path = get_settings_path()
    if os.path.exists(path):
        with open(path, "r") as f:
            data = json.load(f)
        # Merge with defaults
        for k, v in DEFAULT_SETTINGS.items():
            if k not in data:
                data[k] = v
        return data
    return dict(DEFAULT_SETTINGS)


def save_settings(data):
    path = get_settings_path()
    with open(path, "w") as f:
        json.dump(data, f, indent=2)
