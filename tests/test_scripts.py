#!/usr/bin/env python3
"""Unit tests for Mochi Coding Flow helper scripts."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
CONFIG_SCRIPT = SCRIPTS_DIR / "config.py"
WORKSPACE_SCRIPT = SCRIPTS_DIR / "workspace.py"
INSTRUCTION_SCRIPT = SCRIPTS_DIR / "get_instruction.py"


def run_script(
    script: Path, args: list[str], config_path: Path | None = None
) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    if config_path is not None:
        env["MOCHI_CONFIG_PATH"] = str(config_path)
    return subprocess.run(
        [sys.executable, str(script), *args],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )


class TestMochiScripts(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tmp.name).resolve()
        self.config_path = self.tmp_path / "mochi" / "config.json"
        self.fake_repo = self.tmp_path / "Invoke"
        self.fake_repo.mkdir(parents=True, exist_ok=True)
        (self.fake_repo / "AGENTS.md").write_text("# Agents\n", encoding="utf-8")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_config_lifecycle(self) -> None:
        # init creates config
        res = run_script(CONFIG_SCRIPT, ["init"], self.config_path)
        self.assertEqual(res.returncode, 0, res.stderr)
        data = json.loads(res.stdout)
        self.assertEqual(data["status"], "initialized")
        self.assertTrue(self.config_path.exists())
        self.assertEqual(
            list(data["config"]["defaults"]["execution"].keys()),
            ["common", "orchestrator", "worker", "doc-review", "review", "validation"],
        )
        self.assertEqual(data["config"]["defaults"]["execution"]["doc-review"], [])

        # init again preserves existing
        res2 = run_script(CONFIG_SCRIPT, ["init"], self.config_path)
        self.assertEqual(res2.returncode, 0)
        self.assertEqual(json.loads(res2.stdout)["status"], "existing")

        # set user defaults
        res = run_script(
            CONFIG_SCRIPT,
            ["set", "--key", "execution.review", "--value", '["每完成三个阶段进行一次 Review"]'],
            self.config_path,
        )
        self.assertEqual(res.returncode, 0, res.stderr)

        # set project base_path with custom preset name
        res = run_script(
            CONFIG_SCRIPT,
            [
                "set",
                "--repo",
                str(self.fake_repo),
                "--name",
                "clico",
                "--key",
                "base_path",
                "--value",
                '"docs/tasks"',
            ],
            self.config_path,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(json.loads(res.stdout)["preset_name"], "clico")

        # get project config
        res = run_script(
            CONFIG_SCRIPT, ["get", "--repo", str(self.fake_repo)], self.config_path
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        got = json.loads(res.stdout)
        self.assertEqual(got["preset_name"], "clico")
        self.assertEqual(got["preset"]["base_path"], "docs/tasks")
        self.assertEqual(
            got["defaults"]["execution"]["review"], ["每完成三个阶段进行一次 Review"]
        )

        # list presets
        res = run_script(CONFIG_SCRIPT, ["list"], self.config_path)
        self.assertEqual(res.returncode, 0)
        listed = json.loads(res.stdout)["presets"]
        self.assertEqual(len(listed), 1)
        self.assertEqual(listed[0]["name"], "clico")

        # invalid JSON value returns non-zero
        bad = run_script(
            CONFIG_SCRIPT,
            ["set", "--key", "execution.common", "--value", "not-json"],
            self.config_path,
        )
        self.assertNotEqual(bad.returncode, 0)

        # remove key from defaults and whole preset
        rm_key = run_script(
            CONFIG_SCRIPT, ["remove", "--key", "execution.review"], self.config_path
        )
        self.assertEqual(rm_key.returncode, 0, rm_key.stderr)

        rm_preset = run_script(
            CONFIG_SCRIPT, ["remove", "--repo", str(self.fake_repo)], self.config_path
        )
        self.assertEqual(rm_preset.returncode, 0, rm_preset.stderr)
        listed_after = json.loads(
            run_script(CONFIG_SCRIPT, ["list"], self.config_path).stdout
        )["presets"]
        self.assertEqual(listed_after, [])

    def test_workspace_create_and_list(self) -> None:
        run_script(
            CONFIG_SCRIPT,
            [
                "set",
                "--repo",
                str(self.fake_repo),
                "--key",
                "base_path",
                "--value",
                '"docs/tasks"',
            ],
            self.config_path,
        )

        # create with --desc
        res = run_script(
            WORKSPACE_SCRIPT,
            ["create", "--repo", str(self.fake_repo), "--desc", "ads-variant"],
            self.config_path,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        created = Path(res.stdout.strip())
        self.assertTrue(created.is_dir())
        self.assertRegex(created.name, r"^\d{8}-\d{4}-ads-variant$")
        # only root dir created, no empty subdirs
        self.assertEqual(list(created.iterdir()), [])

        # create with --name and verify collision rejection
        res_named = run_script(
            WORKSPACE_SCRIPT,
            ["create", "--repo", str(self.fake_repo), "--name", "custom-task"],
            self.config_path,
        )
        self.assertEqual(res_named.returncode, 0, res_named.stderr)
        dup = run_script(
            WORKSPACE_SCRIPT,
            ["create", "--repo", str(self.fake_repo), "--name", "custom-task"],
            self.config_path,
        )
        self.assertNotEqual(dup.returncode, 0)

        # list tasks
        res_list = run_script(
            WORKSPACE_SCRIPT, ["list", "--repo", str(self.fake_repo)], self.config_path
        )
        self.assertEqual(res_list.returncode, 0, res_list.stderr)
        names = {t["name"] for t in json.loads(res_list.stdout)["tasks"]}
        self.assertIn("custom-task", names)
        self.assertIn(created.name, names)

    def test_get_instruction_roles_and_paths(self) -> None:
        run_script(
            CONFIG_SCRIPT,
            ["set", "--key", "execution.common", "--value", '["遵循通用规范"]'],
            self.config_path,
        )
        run_script(
            CONFIG_SCRIPT,
            ["set", "--key", "execution.validation", "--value", '["使用 Ego Lite"]'],
            self.config_path,
        )
        run_script(
            CONFIG_SCRIPT,
            [
                "set",
                "--repo",
                str(self.fake_repo),
                "--key",
                "base_path",
                "--value",
                '"docs/tasks"',
            ],
            self.config_path,
        )
        run_script(
            CONFIG_SCRIPT,
            [
                "set",
                "--repo",
                str(self.fake_repo),
                "--key",
                "context",
                "--value",
                '["AGENTS.md"]',
            ],
            self.config_path,
        )
        run_script(
            CONFIG_SCRIPT,
            [
                "set",
                "--repo",
                str(self.fake_repo),
                "--key",
                "execution.worker",
                "--value",
                '["运行单测"]',
            ],
            self.config_path,
        )

        task_dir = Path(
            run_script(
                WORKSPACE_SCRIPT,
                ["create", "--repo", str(self.fake_repo), "--name", "t1"],
                self.config_path,
            ).stdout.strip()
        )
        (task_dir / "docs").mkdir()
        (task_dir / "docs" / "index.md").write_text("# Index\n", encoding="utf-8")
        extra_ref = self.tmp_path / "extra.html"
        extra_ref.write_text("<html></html>", encoding="utf-8")
        missing_ref = self.tmp_path / "missing.md"

        # worker should see common + worker, NOT validation; design/ does not exist so omitted
        res_worker = run_script(
            INSTRUCTION_SCRIPT,
            [
                "--role",
                "worker",
                "--repo",
                str(self.fake_repo),
                "--task-dir",
                str(task_dir),
                "--references",
                str(extra_ref),
                str(missing_ref),
            ],
            self.config_path,
        )
        self.assertEqual(res_worker.returncode, 0, res_worker.stderr)
        out = res_worker.stdout
        self.assertIn(str((REPO_ROOT / "references" / "worker.md").resolve()), out)
        self.assertIn(str((self.fake_repo / "AGENTS.md").resolve()), out)
        self.assertIn(str((task_dir / "docs" / "index.md").resolve()), out)
        self.assertNotIn(str(task_dir / "design"), out)
        self.assertIn(str(extra_ref.resolve()), out)
        self.assertIn(str(missing_ref.resolve()), out)
        self.assertIn("遵循通用规范", out)
        self.assertIn("运行单测", out)
        self.assertNotIn("使用 Ego Lite", out)

        # validation role without task-dir (Lightweight Flow) should see validation, not worker
        res_val = run_script(
            INSTRUCTION_SCRIPT,
            ["--role", "validation", "--repo", str(self.fake_repo)],
            self.config_path,
        )
        self.assertEqual(res_val.returncode, 0, res_val.stderr)
        self.assertIn("使用 Ego Lite", res_val.stdout)
        self.assertNotIn("运行单测", res_val.stdout)

    def test_doc_review_config_and_legacy_compatibility(self) -> None:
        # 1. set / get / remove execution.doc-review at both user and project scopes
        res = run_script(CONFIG_SCRIPT, ["init"], self.config_path)
        self.assertEqual(res.returncode, 0, res.stderr)

        user_doc_review = ["使用 Pigeon Doc Review Preset"]
        project_doc_review = ["重点审查跨边界契约与异常兜底"]
        user_code_review = ["每完成三个阶段进行一次代码 Review"]

        self.assertEqual(
            run_script(
                CONFIG_SCRIPT,
                ["set", "--key", "execution.doc-review", "--value", json.dumps(user_doc_review, ensure_ascii=False)],
                self.config_path,
            ).returncode,
            0,
        )
        self.assertEqual(
            run_script(
                CONFIG_SCRIPT,
                ["set", "--key", "execution.review", "--value", json.dumps(user_code_review, ensure_ascii=False)],
                self.config_path,
            ).returncode,
            0,
        )
        self.assertEqual(
            run_script(
                CONFIG_SCRIPT,
                [
                    "set",
                    "--repo",
                    str(self.fake_repo),
                    "--key",
                    "execution.doc-review",
                    "--value",
                    json.dumps(project_doc_review, ensure_ascii=False),
                ],
                self.config_path,
            ).returncode,
            0,
        )

        got = json.loads(
            run_script(
                CONFIG_SCRIPT, ["get", "--repo", str(self.fake_repo)], self.config_path
            ).stdout
        )
        self.assertEqual(got["defaults"]["execution"]["doc-review"], user_doc_review)
        self.assertEqual(got["defaults"]["execution"]["review"], user_code_review)
        self.assertEqual(got["preset"]["execution"]["doc-review"], project_doc_review)

        # remove project-level then user-level execution.doc-review
        rm_proj = run_script(
            CONFIG_SCRIPT,
            ["remove", "--repo", str(self.fake_repo), "--key", "execution.doc-review"],
            self.config_path,
        )
        self.assertEqual(rm_proj.returncode, 0, rm_proj.stderr)
        rm_user = run_script(
            CONFIG_SCRIPT,
            ["remove", "--key", "execution.doc-review"],
            self.config_path,
        )
        self.assertEqual(rm_user.returncode, 0, rm_user.stderr)

        got_after = json.loads(
            run_script(
                CONFIG_SCRIPT, ["get", "--repo", str(self.fake_repo)], self.config_path
            ).stdout
        )
        self.assertNotIn("doc-review", got_after["preset"]["execution"])
        self.assertNotIn("doc-review", got_after["defaults"]["execution"])
        self.assertEqual(got_after["defaults"]["execution"]["review"], user_code_review)

        # 2. legacy config.json without doc-review key remains readable and usable
        legacy_cfg = {
            "defaults": {
                "context": [],
                "execution": {
                    "common": ["LEGACY_COMMON_RULE"],
                    "orchestrator": ["LEGACY_ORCH_RULE"],
                    "worker": ["LEGACY_WORKER_RULE"],
                    "review": ["LEGACY_CODE_REVIEW_RULE"],
                    "validation": ["LEGACY_VAL_RULE"],
                },
            },
            "presets": {
                "legacy": {
                    "repo": str(self.fake_repo),
                    "base_path": "docs/tasks",
                    "execution": {
                        "common": ["LEGACY_PROJ_COMMON"],
                        "review": ["LEGACY_PROJ_CODE_REVIEW"],
                    },
                }
            },
        }
        self.config_path.write_text(
            json.dumps(legacy_cfg, ensure_ascii=False, indent=2), encoding="utf-8"
        )

        res_get = run_script(
            CONFIG_SCRIPT, ["get", "--repo", str(self.fake_repo)], self.config_path
        )
        self.assertEqual(res_get.returncode, 0, res_get.stderr)

        res_doc_rev = run_script(
            INSTRUCTION_SCRIPT,
            ["--role", "doc-reviewer", "--repo", str(self.fake_repo)],
            self.config_path,
        )
        self.assertEqual(res_doc_rev.returncode, 0, res_doc_rev.stderr)
        self.assertIn("LEGACY_COMMON_RULE", res_doc_rev.stdout)
        self.assertIn("LEGACY_PROJ_COMMON", res_doc_rev.stdout)
        self.assertNotIn("文档 Review 策略", res_doc_rev.stdout)
        self.assertNotIn("LEGACY_CODE_REVIEW_RULE", res_doc_rev.stdout)
        self.assertNotIn("LEGACY_PROJ_CODE_REVIEW", res_doc_rev.stdout)
        self.assertNotIn("LEGACY_ORCH_RULE", res_doc_rev.stdout)
        self.assertNotIn("LEGACY_WORKER_RULE", res_doc_rev.stdout)
        self.assertNotIn("LEGACY_VAL_RULE", res_doc_rev.stdout)

        res_code_rev = run_script(
            INSTRUCTION_SCRIPT,
            ["--role", "reviewer", "--repo", str(self.fake_repo)],
            self.config_path,
        )
        self.assertEqual(res_code_rev.returncode, 0, res_code_rev.stderr)
        self.assertIn("LEGACY_CODE_REVIEW_RULE", res_code_rev.stdout)
        self.assertIn("LEGACY_PROJ_CODE_REVIEW", res_code_rev.stdout)

    def test_get_instruction_doc_reviewer_isolation_and_errors(self) -> None:
        cfg = {
            "defaults": {
                "context": [],
                "execution": {
                    "common": ["USER_COMMON_SENTINEL"],
                    "orchestrator": ["USER_ORCH_SENTINEL"],
                    "worker": ["USER_WORKER_SENTINEL"],
                    "doc-review": ["USER_DOC_REVIEW_SENTINEL"],
                    "review": ["USER_CODE_REVIEW_SENTINEL"],
                    "validation": ["USER_VALIDATION_SENTINEL"],
                },
            },
            "presets": {
                "demo": {
                    "repo": str(self.fake_repo),
                    "base_path": "docs/tasks",
                    "context": ["AGENTS.md"],
                    "execution": {
                        "common": ["PROJ_COMMON_SENTINEL"],
                        "orchestrator": ["PROJ_ORCH_SENTINEL"],
                        "worker": ["PROJ_WORKER_SENTINEL"],
                        "doc-review": ["PROJ_DOC_REVIEW_SENTINEL"],
                        "review": ["PROJ_CODE_REVIEW_SENTINEL"],
                        "validation": ["PROJ_VALIDATION_SENTINEL"],
                    },
                }
            },
        }
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        self.config_path.write_text(
            json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8"
        )

        task_dir = self.fake_repo / "docs" / "tasks" / "20261204-doc-review-test"
        (task_dir / "docs").mkdir(parents=True)
        (task_dir / "docs" / "index.md").write_text("# Index\n", encoding="utf-8")
        (task_dir / "docs" / "technical-design.md").write_text("# Design\n", encoding="utf-8")
        (task_dir / "design").mkdir(parents=True)
        (task_dir / "design" / "screen.html").write_text("<html></html>", encoding="utf-8")
        (task_dir / "assets").mkdir(parents=True)
        (task_dir / "assets" / "context.md").write_text("# Process Notes\n", encoding="utf-8")

        res_doc = run_script(
            INSTRUCTION_SCRIPT,
            [
                "--role",
                "doc-reviewer",
                "--repo",
                str(self.fake_repo),
                "--task-dir",
                str(task_dir),
            ],
            self.config_path,
        )
        self.assertEqual(res_doc.returncode, 0, res_doc.stderr)
        out = res_doc.stdout

        # role display name & dual authoritative specs
        self.assertIn("独立文档审查者（Document Reviewer）", out)
        self.assertIn(str((REPO_ROOT / "references" / "doc-reviewer.md").resolve()), out)
        self.assertIn(str((REPO_ROOT / "references" / "documentation.md").resolve()), out)

        # allowed execution instructions only
        self.assertIn("**通用规则：**", out)
        self.assertIn("**文档 Review 策略：**", out)
        self.assertIn("USER_COMMON_SENTINEL", out)
        self.assertIn("PROJ_COMMON_SENTINEL", out)
        self.assertIn("USER_DOC_REVIEW_SENTINEL", out)
        self.assertIn("PROJ_DOC_REVIEW_SENTINEL", out)

        # forbidden execution sections and sentinels must not leak
        for forbidden in [
            "**编排者要求：**",
            "**Worker 要求：**",
            "**Review 策略：**",
            "**运行走查要求：**",
            "USER_ORCH_SENTINEL",
            "PROJ_ORCH_SENTINEL",
            "USER_WORKER_SENTINEL",
            "PROJ_WORKER_SENTINEL",
            "USER_CODE_REVIEW_SENTINEL",
            "PROJ_CODE_REVIEW_SENTINEL",
            "USER_VALIDATION_SENTINEL",
            "PROJ_VALIDATION_SENTINEL",
        ]:
            self.assertNotIn(forbidden, out)

        # task materials include docs/index.md, docs/, design/ and exclude assets/context.md
        self.assertIn(str((task_dir / "docs" / "index.md").resolve()), out)
        self.assertIn(f"{(task_dir / 'docs').resolve()}/", out)
        self.assertIn(f"{(task_dir / 'design').resolve()}/", out)
        self.assertNotIn(str((task_dir / "assets").resolve()), out)
        self.assertNotIn("context.md", out)

        # code reviewer and other execution roles must never leak doc-review config
        for other_role in ["reviewer", "orchestrator", "worker", "validation"]:
            res_other = run_script(
                INSTRUCTION_SCRIPT,
                [
                    "--role",
                    other_role,
                    "--repo",
                    str(self.fake_repo),
                    "--task-dir",
                    str(task_dir),
                ],
                self.config_path,
            )
            self.assertEqual(res_other.returncode, 0, res_other.stderr)
            self.assertNotIn("USER_DOC_REVIEW_SENTINEL", res_other.stdout)
            self.assertNotIn("PROJ_DOC_REVIEW_SENTINEL", res_other.stdout)
            self.assertNotIn("**文档 Review 策略：**", res_other.stdout)
            self.assertNotIn("doc-reviewer.md", res_other.stdout)
            self.assertNotIn("documentation.md", res_other.stdout)
            if other_role == "reviewer":
                self.assertIn("USER_CODE_REVIEW_SENTINEL", res_other.stdout)
                self.assertIn("PROJ_CODE_REVIEW_SENTINEL", res_other.stdout)

        # unsupported role fails with non-zero exit code
        res_bad_role = run_script(
            INSTRUCTION_SCRIPT,
            ["--role", "invalid-role", "--repo", str(self.fake_repo)],
            self.config_path,
        )
        self.assertNotEqual(res_bad_role.returncode, 0)

    def test_doc_reviewer_filters_task_assets_from_context_and_references(self) -> None:
        task_dir = self.fake_repo / "docs" / "tasks" / "20261204-assets-isolation"
        (task_dir / "docs").mkdir(parents=True)
        (task_dir / "docs" / "index.md").write_text("# Index\n", encoding="utf-8")
        (task_dir / "assets" / "nested").mkdir(parents=True)
        (task_dir / "assets" / "context.md").write_text("# Process Notes\n", encoding="utf-8")
        (task_dir / "assets" / "nested" / "notes.md").write_text("# Notes\n", encoding="utf-8")
        (task_dir / "assets-extra").mkdir(parents=True)
        (task_dir / "assets-extra" / "note.md").write_text("# Sibling Note\n", encoding="utf-8")

        user_ctx_file = self.tmp_path / "user-guide.md"
        user_ctx_file.write_text("# User Guide\n", encoding="utf-8")
        missing_asset_file = task_dir / "assets" / "nonexistent-context.md"
        missing_outside_file = self.tmp_path / "still-missing-outside.md"

        cfg = {
            "defaults": {
                "context": [
                    str(user_ctx_file),
                    str(task_dir / "assets"),
                    str(task_dir / "assets" / "context.md"),
                ],
                "execution": {"common": ["USER_COMMON"]},
            },
            "presets": {
                "demo": {
                    "repo": str(self.fake_repo),
                    "base_path": "docs/tasks",
                    "context": [
                        "AGENTS.md",
                        "docs/tasks/20261204-assets-isolation/assets/nested/notes.md",
                        "docs/tasks/20261204-assets-isolation/assets/../assets/context.md",
                        "docs/tasks/20261204-assets-isolation/assets-extra/note.md",
                    ],
                    "execution": {"doc-review": ["DOC_REVIEW_POLICY"]},
                }
            },
        }
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        self.config_path.write_text(
            json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8"
        )

        ref_args = [
            "--references",
            str(task_dir / "assets"),
            str(task_dir / "assets" / "context.md"),
            str(missing_asset_file),
            str(task_dir / "docs" / ".." / "assets" / "nested" / "notes.md"),
            str(task_dir / "assets-extra" / "note.md"),
            str(task_dir / "docs" / "index.md"),
            str(missing_outside_file),
        ]

        res_doc = run_script(
            INSTRUCTION_SCRIPT,
            [
                "--role",
                "doc-reviewer",
                "--repo",
                str(self.fake_repo),
                "--task-dir",
                str(task_dir),
                *ref_args,
            ],
            self.config_path,
        )
        self.assertEqual(res_doc.returncode, 0, res_doc.stderr)
        out = res_doc.stdout

        assets_dir_resolved = (task_dir / "assets").resolve()
        # task assets paths (existing, missing, nested, traversed) must never appear
        for forbidden in [
            f"`{assets_dir_resolved}`",
            f"{assets_dir_resolved}/",
            "context.md",
            "nested/notes.md",
            "nonexistent-context.md",
        ]:
            self.assertNotIn(forbidden, out)

        # legitimate context, sibling assets-extra/, docs/index.md, and outside missing path stay intact
        self.assertIn(str(user_ctx_file.resolve()), out)
        self.assertIn(str((self.fake_repo / "AGENTS.md").resolve()), out)
        self.assertIn(str((task_dir / "assets-extra" / "note.md").resolve()), out)
        self.assertIn(str((task_dir / "docs" / "index.md").resolve()), out)
        self.assertIn(str(missing_outside_file.resolve()), out)

        # when all configured context entries are under assets/, context section is cleanly omitted
        only_assets_cfg = {
            "defaults": {"context": [str(task_dir / "assets" / "context.md")], "execution": {}},
            "presets": {
                "demo": {
                    "repo": str(self.fake_repo),
                    "base_path": "docs/tasks",
                    "context": ["docs/tasks/20261204-assets-isolation/assets"],
                    "execution": {},
                }
            },
        }
        only_assets_cfg_path = self.tmp_path / "mochi" / "only-assets.json"
        only_assets_cfg_path.write_text(
            json.dumps(only_assets_cfg, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        res_doc_only_assets = run_script(
            INSTRUCTION_SCRIPT,
            [
                "--role",
                "doc-reviewer",
                "--repo",
                str(self.fake_repo),
                "--task-dir",
                str(task_dir),
                "--references",
                str(missing_asset_file),
            ],
            only_assets_cfg_path,
        )
        self.assertEqual(res_doc_only_assets.returncode, 0, res_doc_only_assets.stderr)
        self.assertNotIn("### 项目上下文", res_doc_only_assets.stdout)
        self.assertNotIn("以下显式传入的资料路径当前不存在", res_doc_only_assets.stdout)
        self.assertNotIn("nonexistent-context.md", res_doc_only_assets.stdout)

        # non-doc-reviewer roles remain completely unaffected
        for other_role in ["orchestrator", "worker", "reviewer", "validation"]:
            res_other = run_script(
                INSTRUCTION_SCRIPT,
                [
                    "--role",
                    other_role,
                    "--repo",
                    str(self.fake_repo),
                    "--task-dir",
                    str(task_dir),
                    *ref_args,
                ],
                self.config_path,
            )
            self.assertEqual(res_other.returncode, 0, res_other.stderr)
            self.assertIn(str((task_dir / "assets" / "context.md").resolve()), res_other.stdout)
            self.assertIn(str(missing_asset_file.resolve()), res_other.stdout)
            self.assertIn(str((task_dir / "assets-extra" / "note.md").resolve()), res_other.stdout)


if __name__ == "__main__":
    unittest.main()
