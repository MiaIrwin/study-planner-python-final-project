"""
Student Study Planner & Productivity Tracker (CLI)

Features
- Add tasks with subject, description, due date, estimated minutes, and priority
- List tasks (all / by subject / due soon / overdue)
- Mark tasks as complete / reopen
- Simple productivity stats
- Save/load tasks to a JSON file
- Input validation + error handling (try/except)

Run:
    python study_planner.py
"""

from __future__ import annotations

import json
from dataclasses import dataclass, asdict
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional, Tuple


DATA_FILE = "tasks.json"


# -----------------------------
# Data model
# -----------------------------
@dataclass
class Task:
    """Represents a single task in the study planner."""
    task_id: int
    subject: str
    title: str
    due_date: str  # stored as "YYYY-MM-DD"
    est_minutes: int
    priority: int  # 1 (low) - 5 (high)
    status: str = "todo"  # "todo" or "done"
    created_at: str = ""  # "YYYY-MM-DD HH:MM:SS"

    def due_as_date(self) -> date:
        """Convert due_date string to a date object."""
        return datetime.strptime(self.due_date, "%Y-%m-%d").date()

    def is_overdue(self, today: Optional[date] = None) -> bool:
        """Return True if task is overdue and not completed."""
        if today is None:
            today = date.today()
        return self.status != "done" and self.due_as_date() < today

    def days_until_due(self, today: Optional[date] = None) -> int:
        """Return number of days from today until due date (negative if overdue)."""
        if today is None:
            today = date.today()
        return (self.due_as_date() - today).days


# -----------------------------
# Persistence
# -----------------------------
def load_tasks(filepath: str = DATA_FILE) -> Dict[int, Task]:
    """
    Load tasks from a JSON file into a dict {task_id: Task}.

    Args:
        filepath: Path to JSON file.

    Returns:
        Dictionary mapping task_id to Task.
    """
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            raw = json.load(f)
        tasks: Dict[int, Task] = {}
        for item in raw.get("tasks", []):
            t = Task(**item)
            tasks[t.task_id] = t
        return tasks
    except FileNotFoundError:
        return {}
    except (json.JSONDecodeError, TypeError, ValueError):
        # If file is corrupted or wrong format, start fresh (could also raise)
        print("⚠️  Could not read tasks.json (corrupted/invalid). Starting with empty list.")
        return {}


def save_tasks(tasks: Dict[int, Task], filepath: str = DATA_FILE) -> None:
    """
    Save tasks to a JSON file.

    Args:
        tasks: Dictionary mapping task_id to Task.
        filepath: Path to JSON file.
    """
    payload = {"tasks": [asdict(t) for t in tasks.values()]}
    try:
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
    except OSError as e:
        print(f"⚠️  Could not save file: {e}")


# -----------------------------
# Input helpers (validation)
# -----------------------------
def prompt_nonempty(prompt: str) -> str:
    """Prompt user until they enter a non-empty string."""
    while True:
        value = input(prompt).strip()
        if value:
            return value
        print("Please enter something (cannot be empty).")


def prompt_int(prompt: str, min_val: int, max_val: int) -> int:
    """Prompt user for an integer within [min_val, max_val]."""
    while True:
        raw = input(prompt).strip()
        try:
            val = int(raw)
            if min_val <= val <= max_val:
                return val
            print(f"Please enter a number between {min_val} and {max_val}.")
        except ValueError:
            print("Please enter a valid integer.")


def prompt_date(prompt: str) -> str:
    """Prompt user until they enter a valid date in YYYY-MM-DD."""
    while True:
        raw = input(prompt).strip()
        try:
            d = datetime.strptime(raw, "%Y-%m-%d").date()
            return d.strftime("%Y-%m-%d")
        except ValueError:
            print("Please enter a valid date in the format YYYY-MM-DD (e.g., 2026-03-15).")


def next_task_id(tasks: Dict[int, Task]) -> int:
    """Return the next available task id."""
    return (max(tasks.keys()) + 1) if tasks else 1


# -----------------------------
# Core features
# -----------------------------
def add_task(tasks: Dict[int, Task]) -> None:
    """
    Add a new task to tasks dict, with validation.

    Args:
        tasks: Dictionary mapping task_id to Task.
    """
    subject = prompt_nonempty("Subject (e.g., Math, Econ, EU Law): ")
    title = prompt_nonempty("Task title/description: ")
    due_date = prompt_date("Due date (YYYY-MM-DD): ")
    est_minutes = prompt_int("Estimated minutes (5-600): ", 5, 600)
    priority = prompt_int("Priority (1=low ... 5=high): ", 1, 5)

    task_id = next_task_id(tasks)
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    tasks[task_id] = Task(
        task_id=task_id,
        subject=subject,
        title=title,
        due_date=due_date,
        est_minutes=est_minutes,
        priority=priority,
        status="todo",
        created_at=created_at,
    )
    print(f"✅ Added task #{task_id}")


def mark_done(tasks: Dict[int, Task]) -> None:
    """
    Mark a task as done.

    Args:
        tasks: Dictionary mapping task_id to Task.
    """
    if not tasks:
        print("No tasks yet.")
        return
    task_id = prompt_int("Enter task id to mark DONE: ", 1, 10**9)
    task = tasks.get(task_id)
    if not task:
        print("❌ Task id not found.")
        return
    task.status = "done"
    print(f"✅ Task #{task_id} marked as DONE.")


def reopen_task(tasks: Dict[int, Task]) -> None:
    """
    Reopen a completed task.

    Args:
        tasks: Dictionary mapping task_id to Task.
    """
    if not tasks:
        print("No tasks yet.")
        return
    task_id = prompt_int("Enter task id to REOPEN: ", 1, 10**9)
    task = tasks.get(task_id)
    if not task:
        print("❌ Task id not found.")
        return
    task.status = "todo"
    print(f"🔄 Task #{task_id} reopened (back to TODO).")


def delete_task(tasks: Dict[int, Task]) -> None:
    """
    Delete a task.

    Args:
        tasks: Dictionary mapping task_id to Task.
    """
    if not tasks:
        print("No tasks yet.")
        return
    task_id = prompt_int("Enter task id to DELETE: ", 1, 10**9)
    if task_id not in tasks:
        print("❌ Task id not found.")
        return
    del tasks[task_id]
    print(f"🗑️ Task #{task_id} deleted.")


def compute_urgency_score(task: Task, today: Optional[date] = None) -> float:
    """
    Compute a simple urgency score for sorting tasks.

    Higher score = show earlier.

    Score uses:
    - priority (weight)
    - due soon (days_until_due)
    - estimated time (slightly)
    - overdue bonus

    Args:
        task: Task object.
        today: Optional override date.

    Returns:
        Float urgency score.
    """
    if today is None:
        today = date.today()

    d = task.days_until_due(today=today)
    # Base priority weight
    score = task.priority * 10

    # Due date effect: closer due => higher score
    # If overdue, bump a lot.
    if d < 0:
        score += 50 + abs(d) * 2
    else:
        score += max(0, 30 - d * 3)

    # Estimated minutes: longer tasks slightly earlier (so you start sooner)
    score += min(10, task.est_minutes / 60 * 2)

    # Completed tasks should be low urgency
    if task.status == "done":
        score -= 1000

    return score


def format_task(task: Task) -> str:
    """
    Format a task into a readable single-line string.

    Args:
        task: Task object.

    Returns:
        Formatted string.
    """
    today = date.today()
    d = task.days_until_due(today=today)
    if task.status == "done":
        due_txt = "done ✅"
    else:
        if d < 0:
            due_txt = f"OVERDUE by {abs(d)}d ⚠️"
        elif d == 0:
            due_txt = "due TODAY 🔥"
        else:
            due_txt = f"due in {d}d"

    return (
        f"#{task.task_id:03d} | {task.subject:<10} | P{task.priority} | "
        f"{task.due_date} ({due_txt}) | {task.est_minutes:>3} min | {task.title}"
    )


def list_tasks(tasks: Dict[int, Task], mode: str = "all") -> None:
    """
    Print tasks based on a mode.

    Modes:
        - "all": all tasks sorted by urgency
        - "subject": filter by subject
        - "due_soon": due within next 7 days (not done)
        - "overdue": overdue tasks (not done)
        - "done": completed tasks

    Args:
        tasks: Dictionary mapping task_id to Task.
        mode: Filter mode.
    """
    if not tasks:
        print("No tasks yet.")
        return

    today = date.today()
    items = list(tasks.values())

    if mode == "subject":
        subj = prompt_nonempty("Enter subject to filter: ").lower()
        items = [t for t in items if t.subject.lower() == subj]
    elif mode == "due_soon":
        items = [t for t in items if t.status != "done" and 0 <= t.days_until_due(today) <= 7]
    elif mode == "overdue":
        items = [t for t in items if t.is_overdue(today)]
    elif mode == "done":
        items = [t for t in items if t.status == "done"]
    elif mode != "all":
        print("Unknown list mode.")
        return

    items.sort(key=lambda t: compute_urgency_score(t, today=today), reverse=True)

    print("\n--- TASKS ---")
    if not items:
        print("(none)")
        return
    for t in items:
        print(format_task(t))
    print("-------------\n")


def productivity_stats(tasks: Dict[int, Task]) -> None:
    """
    Print simple productivity stats:
    - total tasks
    - completed %
    - total minutes remaining
    - subjects with most remaining workload

    Args:
        tasks: Dictionary mapping task_id to Task.
    """
    if not tasks:
        print("No tasks yet.")
        return

    total = len(tasks)
    done = sum(1 for t in tasks.values() if t.status == "done")
    todo = total - done
    pct = (done / total) * 100 if total else 0.0

    minutes_remaining = sum(t.est_minutes for t in tasks.values() if t.status != "done")

    # Minutes remaining by subject (dictionary usage)
    by_subject: Dict[str, int] = {}
    for t in tasks.values():
        if t.status != "done":
            by_subject[t.subject] = by_subject.get(t.subject, 0) + t.est_minutes

    top_subjects = sorted(by_subject.items(), key=lambda x: x[1], reverse=True)[:5]

    print("\n--- STATS ---")
    print(f"Total tasks: {total}")
    print(f"Completed:  {done} ({pct:.1f}%)")
    print(f"To do:      {todo}")
    print(f"Minutes remaining: {minutes_remaining} (~{minutes_remaining/60:.1f} hours)")

    if top_subjects:
        print("\nWorkload by subject (top):")
        for subj, mins in top_subjects:
            print(f"- {subj}: {mins} min (~{mins/60:.1f}h)")
    print("------------\n")


def clear_completed(tasks: Dict[int, Task]) -> None:
    """
    Remove all completed tasks.

    Args:
        tasks: Dictionary mapping task_id to Task.
    """
    done_ids = [tid for tid, t in tasks.items() if t.status == "done"]
    if not done_ids:
        print("No completed tasks to clear.")
        return
    for tid in done_ids:
        del tasks[tid]
    print(f"🧹 Cleared {len(done_ids)} completed tasks.")


# -----------------------------
# Menu / App loop
# -----------------------------
def print_menu() -> None:
    """Print the main menu."""
    print("=== Study Planner & Productivity Tracker ===")
    print("1) Add task")
    print("2) List all tasks (smart order)")
    print("3) List tasks by subject")
    print("4) List due soon (next 7 days)")
    print("5) List overdue")
    print("6) Mark task as done")
    print("7) Reopen task")
    print("8) Delete task")
    print("9) Stats")
    print("10) Clear completed tasks")
    print("11) Save")
    print("0) Exit")
    print("-------------------------------------------")


def main() -> None:
    """
    Main application loop.
    Loads tasks, then provides interactive menu.
    """
    tasks = load_tasks()
    print(f"Loaded {len(tasks)} tasks.\n")

    while True:
        print_menu()
        choice = input("Choose an option: ").strip()

        if choice == "1":
            add_task(tasks)
        elif choice == "2":
            list_tasks(tasks, mode="all")
        elif choice == "3":
            list_tasks(tasks, mode="subject")
        elif choice == "4":
            list_tasks(tasks, mode="due_soon")
        elif choice == "5":
            list_tasks(tasks, mode="overdue")
        elif choice == "6":
            mark_done(tasks)
        elif choice == "7":
            reopen_task(tasks)
        elif choice == "8":
            delete_task(tasks)
        elif choice == "9":
            productivity_stats(tasks)
        elif choice == "10":
            clear_completed(tasks)
        elif choice == "11":
            save_tasks(tasks)
            print("💾 Saved.")
        elif choice == "0":
            # Ask to save before exiting
            save = input("Save before exit? (y/n): ").strip().lower()
            if save == "y":
                save_tasks(tasks)
                print("💾 Saved.")
            print("Bye!")
            break
        else:
            print("Please choose a valid option.\n")


if __name__ == "__main__":
    main()
