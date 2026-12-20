"""Manage one workspace's decisions locally. This CLI never calls a model."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from anchor_core import base_directory, forget, normalized, options, projects, storage, transaction, workspace


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, default=Path.cwd())
    parser.add_argument("--data", type=Path, help="Override the plugin data folder for this process.")
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("status", help="Show current root, protection and store information.")
    commands.add_parser("list", help="List the stored project names in this working directory.")
    for action in ("show", "forget"):
        commands.add_parser(action).add_argument("name", help="Exact stored project title")
    args = parser.parse_args()
    home = args.data or base_directory()
    cfg = options(home)
    root = normalized(args.workspace)
    dbfile = storage(home, root)
    allowed = workspace(str(root), cfg, home) is not None
    if args.action == "status":
        return dict(workspace=str(root), data_directory=str(home), enabled_for_directory=allowed,
                    exists=dbfile.is_file(), config=str(home / "config.json"))
    if not allowed and args.action != "forget":
        parser.error("This directory is excluded. Only status and forget are available.")
    with transaction(dbfile, create=False) as db:
        records = projects(db) if db else {}
        if args.action == "list":
            return [title for title, _ in records.values()]
        key = args.name.casefold()
        if key not in records:
            parser.error("No project with that exact name in this directory.")
        title, facts = records[key]
        if args.action == "show":
            return {"title": title, "facts": facts}
        forget(db, key)
        return {"forgotten": title}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(main(), ensure_ascii=False, indent=2))
