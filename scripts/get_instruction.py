#!/usr/bin/env python3
"""Assemble role-specific Markdown instructions for Mochi Coding Flow."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPTS_DIR.parent
REFERENCES_DIR = SKILL_ROOT / "references"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from config import (  # noqa: E402
    find_preset_by_repo,
    load_config,
    normalize_repo_path,
    resolve_config_path,
)

ROLE_REFERENCE_MAP = {
    "orchestrator": "orchestrator.md",
    "worker": "worker.md",
    "doc-reviewer": "doc-reviewer.md",
    "reviewer": "reviewer.md",
    "validation": "validation.md",
}

ROLE_SUPPLEMENTAL_REFERENCES: dict[str, list[tuple[str, str]]] = {
    "doc-reviewer": [
        ("documentation.md", "实施级设计文档权威标准"),
    ],
}

ROLE_DISPLAY_MAP = {
    "orchestrator": "编排者（Orchestrator）",
    "worker": "Worker",
    "doc-reviewer": "独立文档审查者（Document Reviewer）",
    "reviewer": "独立审查者（Reviewer）",
    "validation": "运行走查者（Validation）",
}

ROLE_EXECUTION_FIELDS = {
    "orchestrator": ["common", "orchestrator", "review", "validation"],
    "worker": ["common", "worker", "review"],
    "doc-reviewer": ["common", "doc-review"],
    "reviewer": ["common", "review"],
    "validation": ["common", "validation"],
}

EXECUTION_SECTION_LABELS = {
    "common": "通用规则",
    "orchestrator": "编排者要求",
    "worker": "Worker 要求",
    "doc-review": "文档 Review 策略",
    "review": "Review 策略",
    "validation": "运行走查要求",
}


def _is_isolated_task_asset_path(path: Path, isolated_assets_dir: Path | None) -> bool:
    """Return True if path resolves to or inside the isolated task assets directory."""
    if isolated_assets_dir is None:
        return False
    return path.resolve().is_relative_to(isolated_assets_dir)


def _resolve_context_paths(items: Any, base_dir: Path | None) -> list[str]:
    """Resolve configured context paths to absolute paths without reading contents."""
    if not isinstance(items, list):
        return []
    resolved: list[str] = []
    for raw in items:
        if not isinstance(raw, str) or not raw.strip():
            continue
        p = Path(raw.strip()).expanduser()
        if not p.is_absolute() and base_dir is not None:
            p = base_dir / p
        resolved.append(str(p.resolve()))
    return resolved


def _collect_execution_blocks(execution: Any, fields: list[str]) -> list[tuple[str, list[str]]]:
    """Extract non-empty natural language instruction lists for the given fields."""
    if not isinstance(execution, dict):
        return []
    blocks: list[tuple[str, list[str]]] = []
    for field in fields:
        items = execution.get(field)
        if isinstance(items, list):
            cleaned = [str(x).strip() for x in items if str(x).strip()]
            if cleaned:
                blocks.append((field, cleaned))
    return blocks


def assemble_instruction(
    role: str,
    repo: str,
    task_dir: str | None = None,
    references: list[str] | None = None,
    config_path_arg: str | None = None,
) -> str:
    """Build the assembled Markdown prompt for the requested role."""
    norm_repo = normalize_repo_path(repo)
    repo_path = Path(norm_repo)

    config_path = resolve_config_path(config_path_arg)
    cfg = load_config(config_path, auto_init=True)
    defaults = cfg.get("defaults", {}) or {}
    _, preset = find_preset_by_repo(cfg, norm_repo)
    preset = preset or {}

    ref_file = (REFERENCES_DIR / ROLE_REFERENCE_MAP[role]).resolve()
    role_title = ROLE_DISPLAY_MAP[role]

    sections: list[str] = []

    # 1. 角色与通用规范
    role_lines = [
        "### 角色与通用规范",
        "",
        f"你是本次开发任务中的 {role_title}。",
        "",
        "开始执行前，必须读取并遵循：",
        "",
        f"`{ref_file}`",
    ]
    extra_refs = ROLE_SUPPLEMENTAL_REFERENCES.get(role, [])
    if extra_refs:
        role_lines.extend(["", "同时读取并对照以下权威规范：", ""])
        for ref_name, label in extra_refs:
            extra_ref_file = (REFERENCES_DIR / ref_name).resolve()
            role_lines.append(f"- `{extra_ref_file}`（{label}）")
    sections.append("\n".join(role_lines))

    # 2. 项目信息
    proj_lines = [
        "### 项目信息",
        "",
        "主 Repo：",
        "",
        f"`{norm_repo}`",
    ]
    resolved_task_dir: Path | None = None
    missing_paths: list[str] = []
    if task_dir:
        resolved_task_dir = Path(task_dir).expanduser().resolve()
        proj_lines.extend(
            [
                "",
                "当前任务目录：",
                "",
                f"`{resolved_task_dir}`",
            ]
        )
        if not resolved_task_dir.exists():
            missing_paths.append(str(resolved_task_dir))
    proj_lines.extend(
        [
            "",
            "上述路径同时用于后续调用 `get_instruction`。",
        ]
    )
    sections.append("\n".join(proj_lines))

    isolated_assets_dir: Path | None = (
        (resolved_task_dir / "assets").resolve()
        if role == "doc-reviewer" and resolved_task_dir is not None
        else None
    )

    # 3. 项目上下文
    default_ctx = _resolve_context_paths(defaults.get("context"), None)
    preset_ctx = _resolve_context_paths(preset.get("context"), repo_path)
    all_ctx = [
        p
        for p in dict.fromkeys([*default_ctx, *preset_ctx])
        if not _is_isolated_task_asset_path(Path(p), isolated_assets_dir)
    ]
    if all_ctx:
        ctx_lines = ["### 项目上下文", "", "读取以下资料，了解项目规范及相关背景：", ""]
        for p in all_ctx:
            ctx_lines.append(f"- `{p}`")
        sections.append("\n".join(ctx_lines))

    # 4. 原始任务资料及额外资料路径
    task_materials: list[str] = []
    if resolved_task_dir and resolved_task_dir.exists():
        index_md = resolved_task_dir / "docs" / "index.md"
        docs_dir = resolved_task_dir / "docs"
        design_dir = resolved_task_dir / "design"
        if index_md.exists():
            task_materials.append(str(index_md))
        if docs_dir.exists():
            task_materials.append(f"{docs_dir}/")
        if design_dir.exists():
            task_materials.append(f"{design_dir}/")

    extra_materials: list[str] = []
    for raw_ref in references or []:
        p = Path(raw_ref).expanduser().resolve()
        if _is_isolated_task_asset_path(p, isolated_assets_dir):
            continue
        if p.exists():
            extra_materials.append(str(p))
        else:
            missing_paths.append(str(p))

    if task_materials or extra_materials or missing_paths:
        mat_lines = ["### 原始任务资料"]
        if task_materials or extra_materials:
            mat_lines.extend(
                [
                    "",
                    "直接读取本次任务的原始文档、设计稿及相关资料，获取一手信息：",
                    "",
                ]
            )
            for m in [*task_materials, *extra_materials]:
                mat_lines.append(f"- `{m}`")
        if missing_paths:
            mat_lines.extend(
                [
                    "",
                    "以下显式传入的资料路径当前不存在，请向调用方核实：",
                    "",
                ]
            )
            for mp in missing_paths:
                mat_lines.append(f"- `{mp}`")
        sections.append("\n".join(mat_lines))

    # 5 & 6. 用户级与项目级执行补充指令
    fields = ROLE_EXECUTION_FIELDS[role]
    user_blocks = _collect_execution_blocks(defaults.get("execution"), fields)
    if user_blocks:
        u_lines = ["### 用户级执行补充指令", ""]
        for field, items in user_blocks:
            u_lines.append(f"**{EXECUTION_SECTION_LABELS[field]}：**")
            for item in items:
                u_lines.append(f"- {item}")
            u_lines.append("")
        sections.append("\n".join(u_lines).rstrip())

    project_blocks = _collect_execution_blocks(preset.get("execution"), fields)
    if project_blocks:
        p_lines = ["### 项目级执行补充指令", ""]
        for field, items in project_blocks:
            p_lines.append(f"**{EXECUTION_SECTION_LABELS[field]}：**")
            for item in items:
                p_lines.append(f"- {item}")
            p_lines.append("")
        sections.append("\n".join(p_lines).rstrip())

    # 7. 配置优先级及执行要求
    sections.append(
        "\n".join(
            [
                "### 执行要求与配置优先级",
                "",
                "- 遵循以下优先级：`当前任务的用户一次性指令 > 项目级 Preset > 用户级 Defaults > Skill 默认执行策略`。",
                "- 用户级与项目级配置同时保留；如存在语义冲突，以项目级配置为准。",
                "- 以上资料路径均已解析为绝对路径，请直接读取一手文件正文后再开展工作。",
            ]
        )
    )

    return "\n\n".join(sections) + "\n"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Assemble role-specific Markdown instructions for Mochi Coding Flow."
    )
    parser.add_argument(
        "--role",
        required=True,
        choices=sorted(ROLE_REFERENCE_MAP.keys()),
        help="Target execution role.",
    )
    parser.add_argument("--repo", required=True, help="Main repository path.")
    parser.add_argument("--task-dir", help="Optional current task directory path.")
    parser.add_argument(
        "--references",
        nargs="+",
        action="append",
        default=[],
        help="Optional extra reference file or directory paths.",
    )
    parser.add_argument(
        "--config",
        help="Optional override path for config.json.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    flat_refs = [item for group in args.references for item in group]
    try:
        output = assemble_instruction(
            role=args.role,
            repo=args.repo,
            task_dir=args.task_dir,
            references=flat_refs,
            config_path_arg=args.config,
        )
        sys.stdout.write(output)
        return 0
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
