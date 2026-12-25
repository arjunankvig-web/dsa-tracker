# DSA Tracker

A small command-line tool that records the DSA problems you solve and tells you
when to revise them, using spaced repetition. It needs Python 3.9 or later and
has no other dependencies.

## Usage

```bash
python dsa_tracker.py add 1 "Two Sum" --topic arrays   # record a solved problem
python dsa_tracker.py due                              # what to revise today
python dsa_tracker.py review 1                         # solved it again
python dsa_tracker.py review 1 --forgot                # couldn't solve it
python dsa_tracker.py stats                            # totals, topics, streak
```

Data is saved in `~/.dsa_tracker.json`. To use another file, put
`--file path.json` before the command.

## How it works

Each problem has a level. A successful review moves it up one level, and
forgetting it sends it back to the start. The level sets the wait before the
next review: 1, 3, 7, 14, 30, then 60 days.

A streak counts consecutive days with at least one solve or review.

## Tests

```bash
python -m unittest -v
```
