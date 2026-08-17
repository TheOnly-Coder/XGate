import json
import os
from game.constants import SAVE_DIR, SAVE_FILE


def get_save_path():
    home = os.path.expanduser("~")
    path = os.path.join(home, SAVE_DIR, SAVE_FILE)
    return path


def save_game(data):
    save_path = get_save_path()
    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    with open(save_path, "w") as f:
        json.dump(data, f, indent=2)


def load_game():
    save_path = get_save_path()
    if not os.path.exists(save_path):
        return None
    with open(save_path, "r") as f:
        return json.load(f)


def has_save():
    return os.path.exists(get_save_path())


def delete_save():
    save_path = get_save_path()
    if os.path.exists(save_path):
        os.remove(save_path)
