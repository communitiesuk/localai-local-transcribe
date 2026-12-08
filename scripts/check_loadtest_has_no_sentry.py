"""Fails if the loadtest environment could be given anything belonging to Sentry.
"""

import re
import sys
from pathlib import Path
from typing import NamedTuple

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent

DEPLOY_WORKFLOW = ".github/workflows/deploy.yml"
BUILD_SCRIPT = "build-and-push.sh"

JOB_HEADER = "  deploy-loadtest:"
NEXT_JOB = re.compile(r"^  \S")
BUILD_SCRIPT_GUARDS = ('"$ENVIRONMENT" == "loadtest"', 'SENTRY_DSN=""', 'SENTRY_AUTH_TOKEN=""')

BUILD_SCRIPT_MESSAGE = (
    "build-and-push.sh must keep blanking SENTRY_DSN and SENTRY_AUTH_TOKEN for loadtest, so that a "
    "dev's own DSN cannot be baked into a loadtest frontend image."
)
WORKFLOW_MESSAGE = (
    "The deploy-loadtest job must pass no Sentry input: a DSN is baked into the frontend image as "
    "NEXT_PUBLIC_SENTRY_DSN at build time, which no task definition can undo, and a report URI "
    "sends loadtest's CSP violation reports to Sentry."
)
MISSING_JOB_MESSAGE = (
    f"No '{JOB_HEADER.strip()}' line, so this check cannot tell which lines belong to the loadtest "
    "deploy. Update scripts/check_loadtest_has_no_sentry.py to match."
)


class Problem(NamedTuple):
    path: str
    line_number: int
    message: str


def find_problems(workflow: str, build_script: str) -> list[Problem]:
    """Everything in these two files that could give loadtest a Sentry DSN or report URI."""
    problems = []

    if not all(guard in build_script for guard in BUILD_SCRIPT_GUARDS):
        problems.append(Problem(BUILD_SCRIPT, 1, BUILD_SCRIPT_MESSAGE))

    lines = workflow.splitlines()
    if JOB_HEADER not in lines:
        problems.append(Problem(DEPLOY_WORKFLOW, 1, MISSING_JOB_MESSAGE))
        return problems

    first_body_line = lines.index(JOB_HEADER) + 1
    for offset, line in enumerate(lines[first_body_line:]):
        if NEXT_JOB.match(line):
            break
        # Ignore comments; nothing on these lines has a `#` inside a string.
        if "sentry" in line.split("#", 1)[0].casefold():
            problems.append(Problem(DEPLOY_WORKFLOW, first_body_line + 1 + offset, WORKFLOW_MESSAGE))

    return problems


def main() -> int:
    problems = find_problems(
        (REPOSITORY_ROOT / DEPLOY_WORKFLOW).read_text(encoding="utf-8"),
        (REPOSITORY_ROOT / BUILD_SCRIPT).read_text(encoding="utf-8"),
    )
    for problem in problems:
        # The `::error` form makes GitHub show the message against the line in the pull request.
        sys.stdout.write(f"::error file={problem.path},line={problem.line_number}::{problem.message}\n")
    if problems:
        sys.stdout.write(f"{len(problems)} problem(s) found. loadtest must report nothing to Sentry.\n")
        return 1
    sys.stdout.write("No Sentry DSN can reach the loadtest environment.\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
