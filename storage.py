import json
import os
from pathlib import Path

FILENAME = Path(__file__).with_name("tasks.json")


def load_tasks():
    try:
        with FILENAME.open("r", encoding="utf-8") as file:
            tasks = json.load(file)
    except FileNotFoundError:
        return []

    if not isinstance(tasks, list):
        raise ValueError("The task file must contain a list.")

    return tasks


def save_tasks(tasks):
    temporary = FILENAME.with_suffix(".tmp")

    try:
        with temporary.open("w", encoding="utf-8") as file:
            json.dump(tasks, file, indent=4, ensure_ascii=False)

        os.replace(temporary, FILENAME)
    finally:
        if temporary.exists():
            temporary.unlink()
            
