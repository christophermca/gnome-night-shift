"""Write a shields.io endpoint badge with the share of AI-assisted code.

A line counts as AI-assisted when the commit that last changed it has a
Co-Authored-By trailer naming one of AI_NAMES. Settings come from the
environment (see .github/workflows/ai-assisted-badge.yml):

    PATHS        space-separated folders to count       e.g. "src"
    EXTENSIONS   space-separated file types to count    e.g. ".js .css"
    AI_NAMES     co-author names that count as AI       e.g. "Claude Copilot"
    BADGE_FILE   where to write the badge JSON          e.g. "/tmp/ai-assisted.json"
"""

import json
import os
import re
import subprocess
import sys
from functools import cache

IGNORE_REVS_FILE = ".git-blame-ignore-revs"  # formatting commits to skip
BLAME_HEADER = re.compile(r"^(?P<sha>[0-9a-f]{40}) \d+ \d+")


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], check=True, capture_output=True, text=True
    ).stdout


def files_to_count(paths: list[str], extensions: tuple[str, ...]) -> list[str]:
    tracked = git("ls-files", "--", *paths).splitlines()
    return [f for f in tracked if f.endswith(extensions)]


def line_commits(path: str):
    """The commit that last changed each line of `path`, one per line."""
    args = ["blame", "--porcelain"]
    if os.path.exists(IGNORE_REVS_FILE):
        args += ["--ignore-revs-file", IGNORE_REVS_FILE]
    for line in git(*args, "HEAD", "--", path).splitlines():
        header = BLAME_HEADER.match(line)
        if header:
            yield header["sha"]


def ai_trailer(names: list[str]) -> re.Pattern:
    alternatives = "|".join(map(re.escape, names))
    return re.compile(rf"^co-authored-by:\s*({alternatives})\b", re.I | re.M)


def main() -> None:
    paths = os.environ["PATHS"].split()
    extensions = tuple(os.environ["EXTENSIONS"].split())
    trailer = ai_trailer(os.environ["AI_NAMES"].split())
    badge_file = os.environ["BADGE_FILE"]

    @cache
    def is_ai_assisted(sha: str) -> bool:
        return bool(trailer.search(git("log", "-1", "--format=%B", sha)))

    files = files_to_count(paths, extensions)
    if not files:
        sys.exit(
            f"::error::no {' '.join(extensions)} files under "
            f"{' '.join(paths)}: set PATHS and EXTENSIONS"
        )

    commits = [sha for f in files for sha in line_commits(f)]
    ai_lines = sum(is_ai_assisted(sha) for sha in commits)
    percent = round(100 * ai_lines / len(commits)) if commits else 0
    print(
        f"AI-assisted: {ai_lines}/{len(commits)} lines "
        f"in {len(files)} files = {percent}%"
    )

    badge = {
        "schemaVersion": 1,
        "label": "AI-assisted code",
        "message": f"{percent}%",
        "labelColor": "555555",
        "color": "D97757",
    }
    with open(badge_file, "w") as out:
        json.dump(badge, out)


if __name__ == "__main__":
    main()
