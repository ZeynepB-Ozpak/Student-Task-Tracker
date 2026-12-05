import json
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
TASKS_FILE = BASE_DIR / "tasks.json"
SETTINGS_FILE = BASE_DIR / "settings.json"


def _read_json(path, default):
    try:
        with path.open("r", encoding="utf-8") as source:
            return json.load(source)
    except FileNotFoundError:
        return default


def _atomic_write(path, data):
    temporary = path.with_suffix(path.suffix + ".tmp")
    try:
        with temporary.open("w", encoding="utf-8") as target:
            json.dump(data, target, indent=4, ensure_ascii=False)
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()


def load_tasks():
    tasks = _read_json(TASKS_FILE, [])
    if not isinstance(tasks, list):
        raise ValueError("The task file must contain a list.")
    return tasks


def save_tasks(tasks):
    _atomic_write(TASKS_FILE, tasks)


def load_settings():
    settings = _read_json(SETTINGS_FILE, {})
    if not isinstance(settings, dict):
        raise ValueError("The settings file must contain an object.")
    settings.setdefault("nickname", "")
    settings.setdefault("classes", [])
    if not isinstance(settings["classes"], list):
        settings["classes"] = []
    return settings


def save_settings(settings):
    _atomic_write(SETTINGS_FILE, settings)
