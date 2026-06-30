# CLI Task Manager

A beginner-friendly command-line task manager written in Python. Tasks are saved
in `tasks.json`, so they remain available after the program exits.

## Requirements

- Python 3.7 or newer
- No external packages

## Usage

Run these commands from the project folder:

```bash
# Add a task (priority defaults to medium and the due date is optional)
python tasks.py add "Buy groceries" --due 2026-07-05 --priority high
python tasks.py add "Read a chapter" --priority low

# Show all tasks, sorted high → medium → low
python tasks.py list

# Mark a task complete
python tasks.py done 1

# Delete a task
python tasks.py delete 1

# See all commands
python tasks.py --help
```

## JSON structure

`tasks.json` contains a list. Each item in the list is one task:

```json
[
  {
    "id": 1,
    "title": "Buy groceries",
    "due": "2026-07-05",
    "priority": "high",
    "completed": false
  }
]
```

An omitted due date is stored as `null`. The program creates the file when the
first task is added if it does not exist.

## Design notes

`argparse` is part of Python's standard library. It handles command names,
options, help text, and many input errors for us, which keeps the command code
focused on managing tasks.

JSON is used because it maps directly to Python lists, dictionaries, strings,
numbers, booleans, and `None`. It is also easy to inspect by hand. New IDs use
the largest saved ID plus one, so deleting a task does not accidentally create
a duplicate ID. The program validates loaded data and reports malformed JSON,
invalid fields, or duplicate IDs instead of silently overwriting the file.
