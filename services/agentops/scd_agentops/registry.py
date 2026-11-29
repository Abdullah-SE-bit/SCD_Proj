"""The registry of prompt and rubric versions (M13-003, OPS-004).

    python -m scd_agentops.registry [REPOSITORY]     add new versions to config/registry.json

Rubrics are rubrics/<dimension>.json with their own "version"; prompts are config/prompts/<name>.v<N>.txt. A
registered version never changes: edited content needs a new version, and the command refuses otherwise. Every verdict
records the rubric versions it used. A new version needs a new evaluation (P08.02).
"""

import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

PROMPT = re.compile(r"(?P<name>[a-z0-9_]+)\.v(?P<version>[0-9]+)\.txt")
PACKAGED = Path(__file__).with_name("registry.json")


class Changed(ValueError):
    pass


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def current(root: Path) -> list[dict[str, Any]]:
    """Every rubric and prompt file as it is now."""
    found = []
    for path in sorted((root / "rubrics").glob("*.json")):
        version = json.loads(path.read_text(encoding="utf-8"))["version"]
        found.append({"kind": "rubric", "name": path.stem, "version": int(version),
                      "file": path.relative_to(root).as_posix(), "sha256": digest(path)})
    for path in sorted((root / "config" / "prompts").glob("*.txt")):
        match = PROMPT.fullmatch(path.name)
        if not match:
            raise ValueError(f"a prompt file is named <name>.v<number>.txt: {path.name}")
        found.append({"kind": "prompt", "name": match["name"], "version": int(match["version"]),
                      "file": path.relative_to(root).as_posix(), "sha256": digest(path)})
    return found


def merged(registered: list[dict[str, Any]], now: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The registry with new versions added. Old entries stay; a changed registered version is refused."""
    known = {(e["kind"], e["name"], e["version"]): e for e in registered}
    for entry in now:
        key = (entry["kind"], entry["name"], entry["version"])
        if key in known and known[key]["sha256"] != entry["sha256"]:
            raise Changed(f"{entry['file']} changed but is still version {entry['version']}: give it a new version")
        known[key] = entry
    return [known[key] for key in sorted(known)]


def load(path: Path = PACKAGED) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def main(argv: list[str]) -> int:
    root = Path(argv[0] if argv else ".")
    shared = root / "config" / "registry.json"
    registered = load(shared)["entries"] if shared.is_file() else []
    try:
        entries = merged(registered, current(root))
    except (Changed, ValueError, KeyError) as error:
        print(f"stopped: {error}", file=sys.stderr)
        return 1
    text = (json.dumps({"entries": entries}, indent=1) + "\n").encode()
    shared.write_bytes(text)
    (root / "services" / "agentops" / "scd_agentops" / "registry.json").write_bytes(text)
    print(f"{len(entries)} versions registered ({len(entries) - len(registered)} new)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
