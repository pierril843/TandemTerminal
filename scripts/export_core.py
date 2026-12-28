"""Prepare a Matrix-only source folder from the full TandemTerminal checkout."""

import argparse
import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]

# Only these reviewed files travel with the core assets. Never copy a directory recursively.
FILES = (
    ".gitignore",
    "README.md",
    "SKILL.md",
    "agents/openai.yaml",
    "docs/SETUP.md",
    "docs/PUBLICATION.md",
    "scripts/terminal.py",
    "scripts/terminal.ps1",
    "tests/test_terminal.py",
    "assets/base.css",
)
INCLUDES = {"base.css", "panel.html", "log.js"}
PACK_BLOCK = re.compile(
    r"<!-- theme-pack:start -->.*?<!-- theme-pack:end -->", re.DOTALL
)
INCLUDE = re.compile(r"@@FILE:([^@]+)@@")


def read_source(name):
    path = ROOT / name
    if path.resolve() != path or path.is_symlink() or not path.is_file():
        raise ValueError(f"Expected a regular source file at {name}")
    return path.read_bytes()


def core_readme(source):
    """Keep the controls guide readable offline without bundling screenshots."""
    text = PACK_BLOCK.sub("", source.decode("utf-8"))
    text = re.sub(r"!\[([^\]]+)\]\(docs/screenshots/[a-z-]+\.png\)", r"**\1**", text)
    if "docs/screenshots/" in text or "theme-pack:" in text:
        raise ValueError("Review README screenshots before exporting the core")
    return text.encode("utf-8")


def core_assets():
    def text(name):
        return read_source("assets/" + name).decode("utf-8")

    # Keep the normal header, CSP, controls, log rendering and copy behavior.
    # The optional theme picker and its artwork credits form two marked blocks.
    page, count = PACK_BLOCK.subn("", text("terminal.html"))
    if count != 2:
        raise ValueError("Review the terminal template before exporting the core")
    page = INCLUDE.sub(lambda m: m[0] if m[1] in INCLUDES else "", page)
    panel = INCLUDE.sub("", text("panel.html"))
    log = text("log.js")
    if set(INCLUDE.findall(page)) != INCLUDES or log.count("initThemes();") != 1:
        raise ValueError("Core include list or theme initialization has changed")
    log = log.replace("initThemes();", "")

    themes = [row for row in json.loads(text("themes.json")) if row[0] == "matrix"]
    if len(themes) != 1 or len(themes[0]) != 4:
        raise ValueError("Expected exactly one Matrix theme")
    themes[0][1] = ""  # No picker icon in a single-theme build.
    return {
        "assets/terminal.html": page,
        "assets/panel.html": panel,
        "assets/log.js": log,
        "assets/themes.json": json.dumps(themes) + "\n",
    }


def export_core(destination):
    # Read and validate all inputs before creating anything at the destination.
    if any(part.lower() == ".git" for part in destination.resolve().parts):
        raise ValueError("Choose a destination outside Git metadata")
    files = {name: read_source(name) for name in FILES}
    files["README.md"] = core_readme(files["README.md"])
    files.update((name, text.encode("utf-8")) for name, text in core_assets().items())
    for name, content in files.items():
        if name.startswith("assets/"):
            text = content.decode("utf-8")
            if name == "assets/terminal.html":
                text = INCLUDE.sub("", text)
            if re.search(r"@@|data:(?:image|font)/|theme-pack:|https?://", text, re.I):
                raise ValueError(f"Unexpected media, URL or unresolved template in {name}")

    destination.mkdir(parents=True, exist_ok=False)
    for name, content in files.items():
        path = destination / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as output:
            output.write(content)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="A new directory for the source files")
    target = parser.parse_args().destination
    try:
        export_core(target)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Export failed: {exc}\n")
    print(f"Matrix-only source exported to {target.resolve()}")
