"""A small command-line task manager that stores its data in JSON."""

import argparse
import json
from datetime import datetime


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

TASKS_FILE = "tasks.json"
PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}


# ---------------------------------------------------------------------------
# Data loading, validation, and saving
# ---------------------------------------------------------------------------

def load_tasks():
    """Load tasks from disk, returning an empty list when the file is missing."""
    try:
        with open(TASKS_FILE, "r", encoding="utf-8") as file:
            tasks = json.load(file)
    except FileNotFoundError:
        return []
    except json.JSONDecodeError as error:
        raise ValueError(
            f"{TASKS_FILE} contains invalid JSON (line {error.lineno}, "
            f"column {error.colno})."
        ) from error
    except OSError as error:
        raise ValueError(f"Could not read {TASKS_FILE}: {error}") from error

    if not isinstance(tasks, list):
        raise ValueError(f"{TASKS_FILE} must contain a JSON list of tasks.")

    # Validate stored data before using it. This catches hand-edited files and
    # duplicate IDs instead of allowing confusing behavior later.
    seen_ids = set()
    required_fields = {"id", "title", "due", "priority", "completed"}

    for position, task in enumerate(tasks, start=1):
        if not isinstance(task, dict) or not required_fields.issubset(task):
            raise ValueError(f"Task {position} in {TASKS_FILE} has missing fields.")
        if type(task["id"]) is not int or task["id"] < 1:
            raise ValueError(f"Task {position} has an invalid ID.")
        if task["id"] in seen_ids:
            raise ValueError(f"Duplicate task ID {task['id']} found in {TASKS_FILE}.")
        seen_ids.add(task["id"])

        if not isinstance(task["title"], str) or not task["title"].strip():
            raise ValueError(f"Task {task['id']} has an invalid title.")
        if task["priority"] not in PRIORITY_ORDER:
            raise ValueError(f"Task {task['id']} has an invalid priority.")
        if type(task["completed"]) is not bool:
            raise ValueError(f"Task {task['id']} has an invalid completed value.")
        if task["due"] is not None:
            try:
                datetime.strptime(task["due"], "%Y-%m-%d")
            except (TypeError, ValueError) as error:
                raise ValueError(f"Task {task['id']} has an invalid due date.") from error

    return tasks


def save_tasks(tasks):
    """Save the complete task list with readable indentation."""
    try:
        with open(TASKS_FILE, "w", encoding="utf-8") as file:
            json.dump(tasks, file, indent=2)
            file.write("\n")
    except OSError as error:
        raise ValueError(f"Could not save {TASKS_FILE}: {error}") from error


# ---------------------------------------------------------------------------
# Input helpers
# ---------------------------------------------------------------------------

def valid_date(value):
    """Argparse type function: accept only real dates in YYYY-MM-DD format."""
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError as error:
        raise argparse.ArgumentTypeError(
            "due date must be a real date in YYYY-MM-DD format"
        ) from error
    return value


def positive_id(value):
    """Argparse type function: task IDs must be positive whole numbers."""
    try:
        task_id = int(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("task ID must be a whole number") from error
    if task_id < 1:
        raise argparse.ArgumentTypeError("task ID must be greater than zero")
    return task_id


def find_task(tasks, task_id):
    """Return the task with task_id, or None when it does not exist."""
    return next((task for task in tasks if task["id"] == task_id), None)


# ---------------------------------------------------------------------------
# Command handlers
# ---------------------------------------------------------------------------

def add_task(args, tasks):
    """Create and save a new task."""
    title = args.title.strip()
    if not title:
        raise ValueError("Task title cannot be empty.")

    # max + 1 avoids duplicate IDs even when an older task has been deleted.
    next_id = max((task["id"] for task in tasks), default=0) + 1
    tasks.append(
        {
            "id": next_id,
            "title": title,
            "due": args.due,
            "priority": args.priority,
            "completed": False,
        }
    )
    save_tasks(tasks)
    print(f'Added task {next_id}: "{title}"')


def list_tasks(_args, tasks):
    """Print all tasks in a table, with high-priority tasks first."""
    if not tasks:
        print("No tasks found. Add one with: python tasks.py add \"My task\"")
        return

    sorted_tasks = sorted(
        tasks, key=lambda task: (PRIORITY_ORDER[task["priority"]], task["id"])
    )

    headers = ("ID", "Status", "Priority", "Due", "Title")
    rows = [
        (
            str(task["id"]),
            "Done" if task["completed"] else "Open",
            task["priority"].capitalize(),
            task["due"] or "-",
            task["title"],
        )
        for task in sorted_tasks
    ]

    # Calculate each column width so the table adapts to its contents.
    widths = [
        max(len(headers[index]), *(len(row[index]) for row in rows))
        for index in range(len(headers))
    ]

    def format_row(row):
        return " | ".join(value.ljust(widths[index]) for index, value in enumerate(row))

    print(format_row(headers))
    print("-+-".join("-" * width for width in widths))
    for row in rows:
        print(format_row(row))


def complete_task(args, tasks):
    """Mark one task as complete."""
    task = find_task(tasks, args.id)
    if task is None:
        raise ValueError(f"No task found with ID {args.id}.")
    if task["completed"]:
        print(f"Task {args.id} is already complete.")
        return

    task["completed"] = True
    save_tasks(tasks)
    print(f"Marked task {args.id} as complete.")


def delete_task(args, tasks):
    """Delete one task."""
    task = find_task(tasks, args.id)
    if task is None:
        raise ValueError(f"No task found with ID {args.id}.")

    tasks.remove(task)
    save_tasks(tasks)
    print(f"Deleted task {args.id}.")


# ---------------------------------------------------------------------------
# CLI setup and program entry point
# ---------------------------------------------------------------------------

def build_parser():
    """Define the commands and options accepted by the program."""
    parser = argparse.ArgumentParser(
        description="Add, list, complete, and delete tasks."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    add_parser = subparsers.add_parser("add", help="add a new task")
    add_parser.add_argument("title", help="task title")
    add_parser.add_argument("--due", type=valid_date, help="due date (YYYY-MM-DD)")
    add_parser.add_argument(
        "--priority",
        choices=PRIORITY_ORDER.keys(),
        default="medium",
        help="task priority (default: medium)",
    )
    add_parser.set_defaults(handler=add_task)

    list_parser = subparsers.add_parser("list", help="list all tasks")
    list_parser.set_defaults(handler=list_tasks)

    done_parser = subparsers.add_parser("done", help="mark a task as complete")
    done_parser.add_argument("id", type=positive_id, help="ID of the task")
    done_parser.set_defaults(handler=complete_task)

    delete_parser = subparsers.add_parser("delete", help="delete a task")
    delete_parser.add_argument("id", type=positive_id, help="ID of the task")
    delete_parser.set_defaults(handler=delete_task)

    return parser


def main():
    """Parse the command, load data, and run the chosen command."""
    parser = build_parser()
    args = parser.parse_args()

    try:
        tasks = load_tasks()
        args.handler(args, tasks)
    except ValueError as error:
        # parser.error prints a friendly message and exits with a failure code.
        parser.error(str(error))


if __name__ == "__main__":
    main()
