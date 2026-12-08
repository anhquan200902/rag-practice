from storage import add_task, get_tasks
from schemas import TaskCreate
from pydantic import ValidationError
import json

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "add_task",
            "description": "Add a task to the task list",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string", "minLength": 1, "maxLength": 100},
                    "priority": {"type": "string", "enum": ["low", "medium", "high"]},
                },
                "required": ["title", "priority"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_tasks",
            "description": "View the current task list",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
]


def execute_tool(name: str, raw_argument: str) -> str:
    try:
        args = json.loads((raw_argument or "").strip() or "{}")
    except json.JSONDecodeError:
        return json.dumps({"error": "Invalid JSON argument"})
    if not isinstance(args, dict):
        return json.dumps({"error": "Arguments must be a JSON object"})

    if name == "get_tasks":
        tasks = get_tasks()
        return json.dumps(tasks)
    elif name == "add_task":
        try:
            task = TaskCreate(**args)
        except ValidationError as exc:
            return json.dumps({"error": f"Validation error: {exc}"})
        updated = add_task(task.title, task.priority)
        return json.dumps({"status": "ok", "tasks": updated})
    else:
        return json.dumps({"error": f"Unknown tool: {name}"})
