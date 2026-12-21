# Pathminute

Find the critical path and slack in a build dependency graph.

![CI](https://img.shields.io/github/actions/workflow/status/mohesh1502/pathminute/verify.yml?branch=main) ![License](https://img.shields.io/github/license/mohesh1502/pathminute) ![Release](https://img.shields.io/github/v/release/mohesh1502/pathminute)

![Pathminute offline report using synthetic data](preview.png)

## Quickstart

From the checkout with Python 3.10+

    python3 pathminute.py --html demo.json > report.html

python3 -m unittest

Each task has a duration in integer milliseconds and a list of prerequisite names. The sample requires 7,000 ms of work but can finish in 5,600 ms. Expand a row in the offline report to check its dependencies. Zero slack means a delay there delays the build. Assumes unlimited workers and fixed timings. No tasks run. Reports include task names, so review before sharing. Input limits are 2 MiB, 2,000 tasks and 24 hours per task.

Optional UI checks require Playwright and Chrome. MIT.
