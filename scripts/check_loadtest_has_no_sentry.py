"""Fails if the loadtest environment could be given anything belonging to Sentry.

Covers only the paths the sentry_dsn_arn validation in terraform/modules/ecs/variables.tf cannot
reach. The backend and worker DSN arrives from SSM at task launch and is guarded there; these two
are not:



"""

import sys
from pathlib import Path
from typing import NamedTuple

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent

LOADTEST_WORKFLOW = ".github/workflows/deploy-loadtest.yml"
DEPLOY_WORKFLOW = ".github/workflows/deploy.yml"
BUILD_SCRIPT = "build-and-push.sh"

BUILD_SCRIPT_GUARDS = ('"$ENVIRONMENT" == "loadtest"', 'SENTRY_DSN=""', 'SENTRY_AUTH_TOKEN=""')

BUILD_SCRIPT_MESSAGE = (
    "build-and-push.sh must keep blanking SENTRY_DSN and SENTRY_AUTH_TOKEN for loadtest, so that a "
    "dev's own DSN cannot be baked into a loadtest frontend image."
)
LOADTEST_WORKFLOW_MESSAGE = (
    "The loadtest deploy must pass no Sentry input: a DSN is baked into the frontend image as "
    "NEXT_PUBLIC_SENTRY_DSN at build time, which no task definition can undo, and a report URI "
    "sends loadtest's CSP violation reports to Sentry."
)
DEPLOY_WORKFLOW_MESSAGE = (
    "Every job in deploy.yml passes Sentry secrets, so loadtest must not be deployable from it. "
    "Deploy loadtest from deploy-loadtest.yml instead."
)
MISSING_WORKFLOW_MESSAGE = (
    f"No {LOADTEST_WORKFLOW} to check. If the loadtest deploy has moved, update "
    "scripts/check_loadtest_has_no_sentry.py to match."
)


class Problem(NamedTuple):
    path: str
    line_number: int
    message: str


def lines_mentioning(text: str, term: str) -> list[int]:
    """1-based line numbers whose code - ignoring any trailing comment - mentions term."""
    return [
        number for number, line in enumerate(text.splitlines(), start=1) if term in line.split("#", 1)[0].casefold()
    ]


def find_problems(loadtest_workflow: str | None, deploy_workflow: str, build_script: str) -> list[Problem]:
    """Everything in these files that could give loadtest a Sentry DSN or report URI."""
    problems = []

    if not all(guard in build_script for guard in BUILD_SCRIPT_GUARDS):
        problems.append(Problem(BUILD_SCRIPT, 1, BUILD_SCRIPT_MESSAGE))

    if loadtest_workflow is None:
        problems.append(Problem(LOADTEST_WORKFLOW, 1, MISSING_WORKFLOW_MESSAGE))
    else:
        problems += [
            Problem(LOADTEST_WORKFLOW, number, LOADTEST_WORKFLOW_MESSAGE)
            for number in lines_mentioning(loadtest_workflow, "sentry")
        ]

    problems += [
        Problem(DEPLOY_WORKFLOW, number, DEPLOY_WORKFLOW_MESSAGE)
        for number in lines_mentioning(deploy_workflow, "loadtest")
    ]

    return problems


def read_if_present(path: str) -> str | None:
    file = REPOSITORY_ROOT / path
    return file.read_text(encoding="utf-8") if file.is_file() else None


def main() -> int:
    problems = find_problems(
        read_if_present(LOADTEST_WORKFLOW),
        (REPOSITORY_ROOT / DEPLOY_WORKFLOW).read_text(encoding="utf-8"),
        (REPOSITORY_ROOT / BUILD_SCRIPT).read_text(encoding="utf-8"),
    )
    for problem in problems:
        sys.stdout.write(f"::error file={problem.path},line={problem.line_number}::{problem.message}\n")
    if problems:
        sys.stdout.write(f"{len(problems)} problem(s) found. loadtest must report nothing to Sentry.\n")
        return 1
    sys.stdout.write("No Sentry DSN can reach the loadtest environment.\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
