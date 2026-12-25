"""Track solved DSA problems and schedule reviews with spaced repetition."""

import argparse
import json
import os
import sys
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

# Days to wait before each successive review of a problem.
INTERVALS = [1, 3, 7, 14, 30, 60]
DEFAULT_FILE = Path.home() / ".dsa_tracker.json"


def load(path):
    """Return the saved problems, or an empty dict if nothing is saved yet."""
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def save(path, problems):
    """Write to a temporary file first, so a crash can't corrupt the data."""
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(problems, indent=2), encoding="utf-8")
    os.replace(tmp, path)


def add(problems, number, title, topic, today):
    """Record a newly solved problem and schedule its first review."""
    key = str(number)
    if key in problems:
        raise ValueError(f"Problem {number} is already tracked.")
    problems[key] = {
        "title": title,
        "topic": topic.lower(),
        "level": 0,
        "due": (today + timedelta(days=INTERVALS[0])).isoformat(),
        "history": [today.isoformat()],
    }
    return problems[key]


def review(problems, number, remembered, today):
    """Move a problem up one level if remembered, or back to the start."""
    key = str(number)
    if key not in problems:
        raise ValueError(f"Problem {number} is not tracked yet.")
    problem = problems[key]
    if remembered:
        problem["level"] = min(problem["level"] + 1, len(INTERVALS) - 1)
    else:
        problem["level"] = 0
    wait = INTERVALS[problem["level"]]
    problem["due"] = (today + timedelta(days=wait)).isoformat()
    problem["history"].append(today.isoformat())
    return problem


def due(problems, today):
    """Return (number, problem) pairs due for review, most overdue first."""
    # ISO dates sort in calendar order, so they can be compared as strings.
    ready = [(n, p) for n, p in problems.items() if p["due"] <= today.isoformat()]
    return sorted(ready, key=lambda item: (item[1]["due"], int(item[0])))


def streak(problems, today):
    """Count consecutive active days ending today, or yesterday if idle today."""
    active = {day for p in problems.values() for day in p["history"]}
    day = today if today.isoformat() in active else today - timedelta(days=1)
    count = 0
    while day.isoformat() in active:
        count += 1
        day -= timedelta(days=1)
    return count


def build_parser():
    parser = argparse.ArgumentParser(prog="dsa_tracker", description=__doc__)
    parser.add_argument("--file", type=Path, default=DEFAULT_FILE,
                        help="data file (default: %(default)s)")
    commands = parser.add_subparsers(dest="command", required=True)

    p = commands.add_parser("add", help="record a problem you solved")
    p.add_argument("number", type=int)
    p.add_argument("title")
    p.add_argument("--topic", default="general")

    p = commands.add_parser("review", help="record a review")
    p.add_argument("number", type=int)
    p.add_argument("--forgot", action="store_true",
                   help="you couldn't solve it again")

    commands.add_parser("due", help="list problems to review today")
    commands.add_parser("stats", help="show totals, topics and streak")
    return parser


def main(argv=None, today=None):
    args = build_parser().parse_args(argv)
    today = today or date.today()
    try:
        problems = load(args.file)
        if args.command == "add":
            problem = add(problems, args.number, args.title, args.topic, today)
            save(args.file, problems)
            print(f"Added {args.number}. {problem['title']}. "
                  f"First review: {problem['due']}")
        elif args.command == "review":
            problem = review(problems, args.number, not args.forgot, today)
            save(args.file, problems)
            print(f"Reviewed {problem['title']}. Next review: {problem['due']}")
        elif args.command == "due":
            ready = due(problems, today)
            if not ready:
                print("Nothing to review today.")
            for number, problem in ready:
                print(f"{number}. {problem['title']} "
                      f"[{problem['topic']}] due {problem['due']}")
        else:
            print(f"Solved: {len(problems)}")
            print(f"Streak: {streak(problems, today)} day(s)")
            topics = Counter(p["topic"] for p in problems.values())
            for topic, count in topics.most_common():
                print(f"  {topic}: {count}")
    except json.JSONDecodeError:
        print(f"Error: {args.file} is not valid JSON.", file=sys.stderr)
        return 1
    except (ValueError, OSError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
