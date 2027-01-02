#!/usr/bin/env python3
"""Print `true` when a pull request changes only documentation, else `false`.

Usage: ci_docs_only.py BASE HEAD

CI skips the slow jobs only when this prints exactly `true`, so a failure here
(an unknown commit, say) runs everything.
"""

import re
import subprocess
import sys

DOCS = re.compile(r"\.md$|^docs/|^LICENSE$")
# Markdown inside the integration ships with it.
TESTED_DOCS = re.compile(r"^custom_components/")


def changed_files(base: str, head: str) -> list[str]:
    """Return what the branch changed since it left the base, both sides of a rename."""
    diff = ["git", "diff", "--name-only", "--no-renames", "-z", f"{base}...{head}"]
    output = subprocess.run(diff, check=True, capture_output=True, text=True).stdout
    return [name for name in output.split("\0") if name]


def is_docs_only(files: list[str]) -> bool:
    """Return whether there are changes and all of them are documentation."""
    return bool(files) and all(
        DOCS.search(name) and not TESTED_DOCS.search(name) for name in files
    )


if __name__ == "__main__":
    print("true" if is_docs_only(changed_files(sys.argv[1], sys.argv[2])) else "false")
