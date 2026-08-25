import json
from pathlib import Path


MEMORY_FILE = Path(__file__).resolve().parent / "data" / "memory.json"


def create_memory_file():
    """Create the memory file if it does not exist."""

    MEMORY_FILE.parent.mkdir(parents=True, exist_ok=True)

    if not MEMORY_FILE.exists():
        with MEMORY_FILE.open("w", encoding="utf-8") as file:
            json.dump({"tasks": []}, file, indent=4)


def load_memory():
    """Load all remembered tasks."""

    create_memory_file()

    try:
        with MEMORY_FILE.open("r", encoding="utf-8") as file:
            memory = json.load(file)
    except (json.JSONDecodeError, OSError):
        memory = {"tasks": []}
        save_memory(memory)

    if not isinstance(memory, dict) or not isinstance(memory.get("tasks"), list):
        memory = {"tasks": []}
        save_memory(memory)

    return memory


def save_memory(memory):
    """Save memory to JSON file."""

    create_memory_file()

    with MEMORY_FILE.open("w", encoding="utf-8") as file:
        json.dump(memory, file, indent=4)


def add_task_to_memory(task):
    """Store a new task in memory."""

    memory = load_memory()

    for existing_task in memory["tasks"]:
        if (
            existing_task.get("name", "").strip().casefold()
            == task.get("name", "").strip().casefold()
            and existing_task.get("due") == task.get("due")
        ):
            return False

    memory["tasks"].append(task)

    save_memory(memory)
    return True


def get_tasks_from_memory():
    """Return all remembered tasks."""

    memory = load_memory()

    return memory["tasks"]


def clear_memory():
    """Delete all remembered tasks."""

    save_memory({
        "tasks": []
    })