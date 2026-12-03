#!/usr/bin/env python3
"""Manage Mochi Coding Flow user configuration and project presets."""

from __future__ import annotations

import argparse
import copy
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any

DEFAULT_CONFIG_PATH = Path.home() / ".mochi-coding-flow" / "config.json"

DEFAULT_EXECUTION = {
    "common": [],
    "orchestrator": [],
    "worker": [],
    "doc-review": [],
    "review": [],
    "validation": [],
}


def make_empty_config() -> dict[str, Any]:
    """Return a fresh default configuration structure."""
    return {
        "defaults": {
            "context": [],
            "execution": copy.deepcopy(DEFAULT_EXECUTION),
        },
        "presets": {},
    }


def resolve_config_path(config_path: str | None = None) -> Path:
    """Resolve configuration file path from argument, env var, or default."""
    if config_path:
        return Path(config_path).expanduser().resolve()
    env_path = os.environ.get("MOCHI_CONFIG_PATH")
    if env_path:
        return Path(env_path).expanduser().resolve()
    return DEFAULT_CONFIG_PATH


def normalize_repo_path(repo: str) -> str:
    """Normalize a repository path to its resolved absolute string."""
    return str(Path(repo).expanduser().resolve())


def load_config(config_path: Path, auto_init: bool = False) -> dict[str, Any]:
    """Load configuration JSON, optionally initializing if missing."""
    if not config_path.exists():
        if auto_init:
            cfg = make_empty_config()
            save_config(config_path, cfg)
            return cfg
        raise FileNotFoundError(f"Config file not found: {config_path}")

    with config_path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError(f"Invalid config format in {config_path}: expected JSON object")
    data.setdefault("defaults", {})
    data.setdefault("presets", {})
    return data


def save_config(config_path: Path, data: dict[str, Any]) -> None:
    """Atomically write configuration JSON to disk."""
    config_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(
        prefix=".config.", suffix=".tmp", dir=str(config_path.parent)
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.write("\n")
        os.replace(tmp_path, config_path)
    except Exception:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise


def find_preset_by_repo(
    config: dict[str, Any], repo: str
) -> tuple[str | None, dict[str, Any] | None]:
    """Find a preset entry matching the normalized repo path."""
    target = normalize_repo_path(repo)
    presets = config.get("presets", {})
    for name, preset in presets.items():
        if not isinstance(preset, dict):
            continue
        preset_repo = preset.get("repo")
        if preset_repo and normalize_repo_path(preset_repo) == target:
            return name, preset
    return None, None


def _unique_preset_name(presets: dict[str, Any], base_name: str) -> str:
    """Generate a non-colliding preset name based on base_name."""
    if base_name not in presets:
        return base_name
    idx = 2
    while f"{base_name}-{idx}" in presets:
        idx += 1
    return f"{base_name}-{idx}"


def _set_nested(target: dict[str, Any], key_path: str, value: Any) -> None:
    """Set a dot-separated key path inside a dictionary."""
    parts = [p for p in key_path.split(".") if p]
    if not parts:
        raise ValueError("Key path must not be empty")
    curr = target
    for part in parts[:-1]:
        nxt = curr.get(part)
        if nxt is None:
            curr[part] = {}
            nxt = curr[part]
        elif not isinstance(nxt, dict):
            raise ValueError(f"Cannot traverse non-object key '{part}' in '{key_path}'")
        curr = nxt
    curr[parts[-1]] = value


def _remove_nested(target: dict[str, Any], key_path: str) -> bool:
    """Remove a dot-separated key path from a dictionary. Returns True if removed."""
    parts = [p for p in key_path.split(".") if p]
    if not parts:
        raise ValueError("Key path must not be empty")
    curr = target
    for part in parts[:-1]:
        nxt = curr.get(part)
        if not isinstance(nxt, dict):
            return False
        curr = nxt
    if parts[-1] in curr:
        del curr[parts[-1]]
        return True
    return False


def cmd_init(args: argparse.Namespace) -> int:
    config_path = resolve_config_path(args.config)
    existed = config_path.exists()
    cfg = load_config(config_path, auto_init=True)
    print(
        json.dumps(
            {
                "status": "existing" if existed else "initialized",
                "config_path": str(config_path),
                "config": cfg,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def cmd_get(args: argparse.Namespace) -> int:
    config_path = resolve_config_path(args.config)
    cfg = load_config(config_path, auto_init=True)
    defaults = cfg.get("defaults", {})
    if not args.repo:
        print(json.dumps({"defaults": defaults}, ensure_ascii=False, indent=2))
        return 0

    norm_repo = normalize_repo_path(args.repo)
    preset_name, preset = find_preset_by_repo(cfg, norm_repo)
    print(
        json.dumps(
            {
                "repo": norm_repo,
                "preset_name": preset_name,
                "preset": preset,
                "defaults": defaults,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def cmd_set(args: argparse.Namespace) -> int:
    config_path = resolve_config_path(args.config)
    cfg = load_config(config_path, auto_init=True)
    try:
        value = json.loads(args.value)
    except json.JSONDecodeError as exc:
        print(f"Invalid JSON for --value: {exc}", file=sys.stderr)
        return 1

    try:
        if not args.repo:
            defaults = cfg.setdefault("defaults", {})
            _set_nested(defaults, args.key, value)
            save_config(config_path, cfg)
            print(
                json.dumps(
                    {"scope": "defaults", "key": args.key, "value": value, "defaults": defaults},
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return 0

        norm_repo = normalize_repo_path(args.repo)
        presets = cfg.setdefault("presets", {})
        preset_name, preset = find_preset_by_repo(cfg, norm_repo)
        if preset is None:
            base_name = args.name or Path(norm_repo).name or "project"
            preset_name = _unique_preset_name(presets, base_name)
            preset = {"repo": norm_repo}
            presets[preset_name] = preset
        _set_nested(preset, args.key, value)
        save_config(config_path, cfg)
        print(
            json.dumps(
                {
                    "scope": "preset",
                    "preset_name": preset_name,
                    "repo": norm_repo,
                    "key": args.key,
                    "value": value,
                    "preset": preset,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1


def cmd_list(args: argparse.Namespace) -> int:
    config_path = resolve_config_path(args.config)
    cfg = load_config(config_path, auto_init=True)
    presets = cfg.get("presets", {})
    items = []
    for name, preset in presets.items():
        if isinstance(preset, dict):
            items.append(
                {
                    "name": name,
                    "repo": preset.get("repo"),
                    "base_path": preset.get("base_path"),
                }
            )
    print(json.dumps({"presets": items}, ensure_ascii=False, indent=2))
    return 0


def cmd_remove(args: argparse.Namespace) -> int:
    config_path = resolve_config_path(args.config)
    if not config_path.exists():
        print(f"Config file not found: {config_path}", file=sys.stderr)
        return 1
    cfg = load_config(config_path, auto_init=False)

    try:
        if not args.repo:
            if not args.key:
                print("--key is required when removing from defaults", file=sys.stderr)
                return 1
            defaults = cfg.get("defaults", {})
            removed = _remove_nested(defaults, args.key)
            if not removed:
                print(f"Key not found in defaults: {args.key}", file=sys.stderr)
                return 1
            save_config(config_path, cfg)
            print(
                json.dumps(
                    {"scope": "defaults", "removed_key": args.key},
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return 0

        norm_repo = normalize_repo_path(args.repo)
        presets = cfg.get("presets", {})
        preset_name, preset = find_preset_by_repo(cfg, norm_repo)
        if preset_name is None or preset is None:
            print(f"Preset not found for repo: {norm_repo}", file=sys.stderr)
            return 1

        if not args.key:
            del presets[preset_name]
            save_config(config_path, cfg)
            print(
                json.dumps(
                    {"scope": "preset", "removed_preset": preset_name, "repo": norm_repo},
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return 0

        removed = _remove_nested(preset, args.key)
        if not removed:
            print(
                f"Key not found in preset '{preset_name}': {args.key}",
                file=sys.stderr,
            )
            return 1
        save_config(config_path, cfg)
        print(
            json.dumps(
                {
                    "scope": "preset",
                    "preset_name": preset_name,
                    "removed_key": args.key,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Manage Mochi Coding Flow user configuration and project presets."
    )
    parser.add_argument(
        "--config",
        help="Optional override path for config.json (defaults to ~/.mochi-coding-flow/config.json).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Initialize config.json if it does not exist.")
    p_init.set_defaults(func=cmd_init)

    p_get = sub.add_parser("get", help="Get defaults or project preset + defaults.")
    p_get.add_argument("--repo", help="Main repository path to match preset.")
    p_get.set_defaults(func=cmd_get)

    p_set = sub.add_parser("set", help="Set a configuration value.")
    p_set.add_argument("--repo", help="Main repository path; omit for user defaults.")
    p_set.add_argument("--name", help="Optional preset name when creating a new preset.")
    p_set.add_argument("--key", required=True, help="Dot-separated key path.")
    p_set.add_argument("--value", required=True, help="Valid JSON value.")
    p_set.set_defaults(func=cmd_set)

    p_list = sub.add_parser("list", help="List configured project presets.")
    p_list.set_defaults(func=cmd_list)

    p_rm = sub.add_parser("remove", help="Remove a config field or project preset.")
    p_rm.add_argument("--repo", help="Main repository path; omit for user defaults.")
    p_rm.add_argument("--key", help="Dot-separated key path to remove.")
    p_rm.set_defaults(func=cmd_remove)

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
