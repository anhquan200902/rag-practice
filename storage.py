from pathlib import Path
import json

TASKS_FILE = Path('tasks.json')

def load_notes(folder: str) -> list[dict]:
    folder_path = Path(folder)
    if not folder_path.is_dir():
        return []

    notes = []
    for file_path in folder_path.glob("*.txt"):
        notes.append(
            {
                "filename": file_path.name,
                "content": file_path.read_text(encoding="utf-8"),
            }
        )
    return notes


def get_tasks() -> list[dict]:
    tasks_path = TASKS_FILE
    try:
        with tasks_path.open("r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def add_task(title: str, priority: str):
    tasks_path = TASKS_FILE
    task_list = get_tasks()
    task_list.append({"title": title, "priority": priority.lower()})
    with tasks_path.open("w", encoding="utf-8") as f:
        json.dump(task_list, f, indent=2)

    return task_list
