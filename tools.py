from datetime import date, datetime, timedelta

from memory import (
    add_task_to_memory,
    get_tasks_from_memory
)


# =========================================================
# TOOL 1
# =========================================================

def add_task(name, due):
    """
    Add a study task and deadline to memory.
    """

    name = str(name).strip()
    due = str(due).strip()

    if not name:
        return {"success": False, "message": "Task name cannot be empty."}

    try:
        datetime.strptime(due, "%Y-%m-%d")
    except ValueError:
        return {"success": False, "message": "Deadline must use YYYY-MM-DD format."}

    task = {
        "name": name,
        "due": due,
        "status": "pending"
    }

    if not add_task_to_memory(task):
        return {
            "success": False,
            "duplicate": True,
            "message": "Task already exists in memory.",
            "task": task
        }

    return {
        "success": True,
        "message": f"Task '{name}' added successfully.",
        "task": task
    }


# =========================================================
# TOOL 2
# =========================================================

def build_schedule():
    """
    Build a priority-based study schedule
    using the stored tasks and deadlines.
    """

    tasks = get_tasks_from_memory()

    if not tasks:
        return {
            "success": False,
            "message": "No study tasks found."
        }

    today = datetime.now().date()

    schedule = []

    for task in tasks:
        due_date = None

        try:
            due_date = datetime.strptime(
                task["due"],
                "%Y-%m-%d"
            ).date()

            days_left = (due_date - today).days

        except (TypeError, ValueError):
            days_left = None

        # Decide priority based on deadline
        if days_left is None:
            priority = "INVALID"
        elif days_left < 0:
            priority = "OVERDUE"

        elif days_left <= 1:
            priority = "HIGH"

        elif days_left <= 3:
            priority = "MEDIUM"

        else:
            priority = "LOW"

        study_blocks = []
        if due_date and due_date > today:
            available_days = (due_date - today).days
            block_count = min(max(available_days, 1), 3)
            for block_index in range(block_count):
                block_date = today + timedelta(days=block_index)
                start_hour = 9 if block_index % 2 == 0 else 14
                study_blocks.append({
                    "date": block_date.isoformat(),
                    "start": f"{start_hour:02d}:00",
                    "end": f"{start_hour + 2:02d}:00",
                    "activity": f"{task['name']} preparation"
                })

        schedule.append({
            "name": task["name"],
            "due": task["due"],
            "days_left": days_left,
            "priority": priority,
            "status": task.get("status", "pending"),
            "study_blocks": study_blocks
        })

    # Earliest deadline first
    schedule.sort(
        key=lambda task: task["days_left"] if task["days_left"] is not None else 999999
    )

    return {
        "success": True,
        "schedule": schedule
    }