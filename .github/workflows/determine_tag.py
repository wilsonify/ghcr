#!/usr/bin/env python3
"""
determine_tag.py

Extracts the base image tag from a Dockerfile and optionally writes it to $GITHUB_ENV.

Usage:
    python determine_tag.py <path-to-dockerfile>
"""

import os
import sys
from pathlib import Path
from typing import Optional


def read_dockerfile(path: str) -> list[str]:
    """Read the Dockerfile and return a list of lines."""
    if not os.path.isfile(path):
        raise FileNotFoundError(f"File not found: {path}")
    with open(path, "r", encoding="utf-8") as f:
        return f.readlines()


def find_first_from_line(lines: list[str]) -> str:
    """Return the first FROM line in the Dockerfile."""
    for line in lines:
        if line.strip().upper().startswith("FROM"):
            return line.strip()
    raise ValueError("No FROM line found in Dockerfile")


def strip_build_alias(from_line: str) -> str:
    """Remove any trailing 'AS ...' alias from a FROM line."""
    upper = from_line.upper()
    position = 0
    while True:
        index = upper.find("AS", position)
        if index == -1:
            return from_line
        has_space_before = index > 0 and from_line[index - 1].isspace()
        has_space_after = index + 2 < len(from_line) and from_line[index + 2].isspace()
        if has_space_before and has_space_after:
            return from_line[:index].rstrip()
        position = index + 2


def extract_tag_from_from_line(from_line: str) -> str:
    """Extract the tag (after the last colon) from a FROM line."""
    if ":" not in from_line:
        raise ValueError(f"No tag found in FROM line: {from_line}")
    return from_line.split(":")[-1]


def write_to_github_env(tag: str, github_env: Optional[str] = None) -> None:
    """Write the TAG to $GITHUB_ENV if provided (used in GitHub Actions)."""
    if github_env:
        with open(github_env, "a", encoding="utf-8") as f:
            f.write(f"TAG={tag}\n")


def resolve_dockerfile_path(path: str) -> str:
    """Resolve a CLI path only when it names a Dockerfile in the repository."""
    root = Path.cwd().resolve()
    requested = Path(path)
    if not requested.is_absolute():
        requested = root / requested
    requested = requested.resolve()
    dockerfiles = {
        dockerfile.resolve(): dockerfile
        for dockerfile in root.glob("**/dockerfile")
        if dockerfile.is_file()
    }
    try:
        return str(dockerfiles[requested])
    except KeyError as exc:
        raise FileNotFoundError(f"Dockerfile not found in repository: {path}") from exc


def extract_tag(dockerfile_path: str) -> str:
    """High-level function to extract a tag from a Dockerfile."""
    lines = read_dockerfile(dockerfile_path)
    from_line = find_first_from_line(lines)
    cleaned = strip_build_alias(from_line)
    return extract_tag_from_from_line(cleaned)


def main() -> None:
    if len(sys.argv) != 2:
        print("Usage: python determine_tag.py <path-to-dockerfile>", file=sys.stderr)
        sys.exit(1)

    try:
        dockerfile_path = resolve_dockerfile_path(sys.argv[1])
        tag = extract_tag(dockerfile_path)
        print(f"TAG={tag}")
        write_to_github_env(tag, os.getenv("GITHUB_ENV"))
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
