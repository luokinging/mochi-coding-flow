#!/usr/bin/env python3
"""Manage Mochi Coding Flow task workspaces."""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from config import (  # noqa: E402
    find_preset_by_repo,
    load_config,
    normalize_repo_path,
    resolve_config_path,
)


def _resolve_base_path(repo: str, config_path_arg: str | None) -> Path:
    """Resolve the configured base_path for the given main repository."""
    config_path = resolve_config_path(config_path_arg)
    cfg = load_config(config_path, auto_init=False)
    norm_repo = normalize_repo_path(repo)
    preset_name, preset = find_preset_by_repo(cfg, norm_repo)
    if preset is None:
        raise LookupError(f"No preset configured for repo: {norm_repo}")
    raw_base = preset.get("base_path")
    if not raw_base or not isinstance(raw_base, str):
        raise ValueError(
            f"Preset '{preset_name}' for repo '{norm_repo}' is missing 'base_path'"
        )
    base = Path(raw_base).expanduser()
    if not base.is_absolute():
        base = Path(norm_repo) / base
    return base.resolve()


def _sanitize_desc(desc: str) -> str:
    """Sanitize task description into kebab-case words."""
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "-", desc.strip().lower())
    cleaned = re.sub(r"-{2,}", "-", cleaned).strip("-_")
    if not cleaned:
        raise ValueError("Task description produces an empty directory suffix")
    return cleaned


def cmd_create(args: argparse.Namespace) -> int:
    base_dir = _resolve_base_path(args.repo, args.config)
    if args.name:
        dir_name = args.name.strip()
        if not dir_name or "/" in dir_name or "\\" in dir_name or dir_name in {".", ".."}:
            print(f"Invalid task directory name: {args.name}", file=sys.stderr)
            return 1
    elif args.desc:
        stamp = datetime.now().strftime("%Y%m%d-%H%M")
        dir_name = f"{stamp}-{_sanitize_desc(args.desc)}"
    else:
        print("Either --desc or --name must be provided", file=sys.stderr)
        return 1

    target = base_dir / dir_name
    if target.exists():
        print(f"Task directory already exists: {target}", file=sys.stderr)
        return 1

    target.mkdir(parents=True, exist_ok=False)
    print(str(target))
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    base_dir = _resolve_base_path(args.repo, args.config)
    tasks = []
    if base_dir.exists() and base_dir.is_dir():
        for entry in sorted(base_dir.iterdir(), key=lambda p: p.name, reverse=True):
            if entry.is_dir() and not entry.name.startswith("."):
                tasks.append({"name": entry.name, "path": str(entry.resolve())})
    print(json.dumps({"base_path": str(base_dir), "tasks": tasks}, ensure_ascii=False, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Create and query Mochi Coding Flow task workspaces."
    )
    parser.add_argument(
        "--config",
        help="Optional override path for config.json.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_create = sub.add_parser("create", help="Create a new task workspace directory.")
    p_create.add_argument("--repo", required=True, help="Main repository path.")
    p_create.add_argument("--desc", help="Short English description for YYYYMMDD-HHmm-<desc>.")
    p_create.add_argument("--name", help="Explicit custom task directory name.")
    p_create.set_defaults(func=cmd_create)

    p_list = sub.add_parser("list", help="List existing task directories.")
    p_list.add_argument("--repo", required=True, help="Main repository path.")
    p_list.set_defaults(func=cmd_list)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
