# 最终实施文档：实施级设计文档规范与开发前文档 Review-Fix 机制

本文档基于分支 `feat/luoking/design-doc-granularity-review`（当前 HEAD：`ba97961`）的实际实现编写，面向后续维护与演进 Mochi Coding Flow 的开发者和 Agent，提供机制级代码落点与维护导航。

## 1. 核心机制与代码落点

### 1.1 实施级设计文档权威标准与文档分工

全系统的设计文档粒度标准唯一收口在 `references/documentation.md`：

- **第 1 节（文档定位）**新增四类持久化文档资产（需求文档、实施级技术设计文档、最终实施文档 `implementation.md`、PR 描述）的生命周期分工表与衔接约束。
- **第 7 节（实施级技术设计文档规范）**定义 1～6 层抽象谱系、对话协作等级（L1–L4）与落盘文档粒度的双通道解耦机制、“两名资深工程师各自实现无行为/数据/契约分歧”的检验尺子、三大实质维度（架构与边界、契约与规范、工程机制与存量挂载）及按需裁剪原则，并沿用既有广告草稿与批次场景给出正反例对照。
- 原第 7～9 节顺延为第 8～10 节；第 8 节明确 `implementation.md` 聚焦第 5～6 层代码导航且不在编码变更设计时替代设计文档更新，第 10 节补充实施级设计文档的写入前核查项。

维护注意：后续修改实施级文档粒度要求时只更新 `references/documentation.md` 第 7 节；其余流程与角色规范只引用该章节，不得复制明细条款以免口径分叉。

### 1.2 独立的 `execution.doc-review` 配置体系

为避免开发阶段代码审查的触发频率与编排修复规则误干扰开发前文档审查，配置层将文档审查与代码审查彻底拆分为两个平级自然语言数组：

- **`scripts/config.py`**：`DEFAULT_EXECUTION` 在 `worker` 与 `review` 之间新增 `"doc-review": []`。`make_empty_config()` 与 `config.py init` 自动带出完整六类执行配置键；`set` 与 `remove` 通过既有 `_set_nested()` / `_remove_nested()` 按点号路径原生支持 `--key execution.doc-review`；`get` 维持既有契约返回完整用户级/项目级配置对象；`load_config()` 保持对缺失 `doc-review` 键的存量配置文件宽容兼容。
- **`references/configuration.md`**：在完整配置示例、第 4.3 节执行补充指令表、第 8/9 节脚本与自然语言配置示例以及第 10 节使用说明中补全 `doc-review`，明确与 `review` 互不隐式借用、仅配置独立方法时启用及存量兼容规则。

### 1.3 `doc-reviewer` 角色规范与确定性指令组装

开发前文档审查作为独立角色 `doc-reviewer` 接入 Mochi 角色体系，与开发阶段代码审查角色 `reviewer` 并行隔离：

- **`references/doc-reviewer.md`**（新增）：定义独立资深架构师定位、一手资料准备与**只读实查项目现有代码库**要求、六维实质审查清单与排除项、三级严重程度（`阻断实施` / `一般建议` / `待确认风险`）及用户决策边界标注的结构化输出契约，并守住“只审不改”边界。
- **`references/reviewer.md`**：仅更新标题为“独立代码审查规范（Reviewer）”并在第 1 节声明其专责开发阶段代码审查（`reviewer` / `execution.review`），与 `doc-reviewer` 边界清晰、其余代码审查规则零改动。
- **`scripts/get_instruction.py`**：
  - `ROLE_REFERENCE_MAP` 新增 `"doc-reviewer": "doc-reviewer.md"`，`ROLE_DISPLAY_MAP` 新增 `"doc-reviewer": "独立文档审查者（Document Reviewer）"`。
  - 新增 `ROLE_SUPPLEMENTAL_REFERENCES`，为 `doc-reviewer` 同步附加 `references/documentation.md` 的解析后绝对路径（“同时读取并对照以下权威规范”），使外部审查者在任意工作目录下无需猜路径即可获取双权威规范，同时保证其余 4 个既有角色输出逐字零变更。
  - `ROLE_EXECUTION_FIELDS["doc-reviewer"] = ["common", "doc-review"]`，`EXECUTION_SECTION_LABELS["doc-review"] = "文档 Review 策略"`，严格隔离 `review`、`orchestrator`、`worker` 与 `validation`。
  - 新增 `_is_isolated_task_asset_path(path, isolated_assets_dir)`，基于 `Path.resolve().is_relative_to()` 精确识别等于或位于 `<task-dir>/assets` 下的路径（避免前缀误伤 `assets-extra/` 等兄弟目录）。当 `role == "doc-reviewer"` 且传入 `--task-dir` 时，在 `assemble_instruction()` 中同时对配置 `context`（defaults + preset）与显式 `--references` 两条渠道统一过滤该路径集合（无论路径是否存在，均不生成阅读指令也不在缺失路径列表中泄露）。
- **`references/instruction.md`**：同步更新 `--role` 枚举、角色规范映射、执行配置矩阵、第 4.2 节 `doc-reviewer` 的 `assets/` 双渠道过滤规则及第 6.3 节 `Doc Reviewer` 动态补充信息规范。

### 1.4 开发前文档 Review-Fix 闭环与跨流程衔接

- **`references/technical-design.md`**：第 6 节解耦 L1–L4 对话深度与落盘文档粒度并指向 `documentation.md`；第 7 节拆分为 `7.1 实施级文档沉淀`、`7.2 开发前文档 Review-Fix 闭环`、`7.3 最终整体方案收口与手动触发`，唯一收口默认最多 1 轮与显式复审例外、外部工具调用失败兜底（不静默跳过、不擅自替换未配置工具）、三类分级修复权限，以及 `独立审查中`（记录可查询/可恢复会话或执行 ID、调用工具与触发时间，不可恢复时走故障兜底）与 `待核实`（留存原始审查意见摘要或可读取位置）的断点恢复规则。
- **`references/standard-flow.md`**：第 4 节在实施级设计文档落盘后、最终整体收口前接入配置驱动的文档 Review-Fix（默认最多 1 轮，轮次与显式复审例外指向 `technical-design.md`），第 5 节对齐代码审查（`execution.review`）与文档更新顺序。
- **`references/lightweight-flow.md`**：保持非 L3 普通变更零设计文档、零文档 Review；第 6.2 节明确 L3+ 系统级变更沉淀设计文档时对齐实施级标准，仅“先设计后编码”且配置了 `execution.doc-review` 时按 `technical-design.md` 规则在编码前衔接文档 Review-Fix。
- **`references/orchestrator.md`**：第 2.1 节明确消费实施级设计文档，补充跳过设计直接开工时对未达 1～4 层标准文档的前置保护提醒；第 6 节明确专指开发阶段代码审查（`execution.review` / `--role reviewer`）。
- **`references/workspace.md`**：第 5.2、5.4、6 节同步文档审查状态枚举（`未开始` / `独立审查中` / `待核实` / `待用户拍板` / `已收口`）、在途调用标识、原始意见留存、修复分流记录及中断恢复防重规则。
- **`SKILL.md`、`README.md`、`README.zh-CN.md`**：同步新增手动触发“文档 Review-Fix”能力入口、Reference 导航表与中英文仓库目录树中的 `references/doc-reviewer.md`，以及 L1–L4 与落盘粒度解耦和独立 `execution.doc-review` 说明。

## 2. 自动化测试与验证落点

- **`tests/test_scripts.py`**：
  - `test_config_lifecycle`：校验 `config.py init` 默认包含六类执行键及 `"doc-review": []`。
  - `test_doc_review_config_and_legacy_compatibility`：验证用户级与项目级 `execution.doc-review` 的 `set`/`get`/`remove`，以及缺少 `doc-review` 键的存量配置文件平滑兼容。
  - `test_get_instruction_doc_reviewer_isolation_and_errors`：验证 `doc-reviewer` 注入双权威规范绝对路径、与 `reviewer` 双向配置隔离、`docs/` 自动加载、`assets/context.md` 默认隔离及非法角色非零退出。
  - `test_doc_reviewer_filters_task_assets_from_context_and_references`：回归验证当用户/项目 `context`（绝对/相对/路径穿越）或 `--references`（存在/不存在）显式传入 `<task-dir>/assets` 时均被统一拦截，而兄弟目录 `assets-extra/` 与其余 4 个角色不受影响。

## 3. 实施中的关键决策与维护提示

1. **过程上下文隔离在脚本层双渠道强约束**：独立 Code Review 发现仅依赖默认不扫描 `assets/` 可被 `--references` 或项目 `context` 绕过，因此在 `scripts/get_instruction.py` 中对 `doc-reviewer` 统一做 `is_relative_to(task_dir/assets)` 过滤。未来如调整任务目录内部过程资产路径，应同步更新 `_is_isolated_task_asset_path()` 的隔离根目录。
2. **双规范注入仅作用于需要附加权威标准的角色**：通过 `ROLE_SUPPLEMENTAL_REFERENCES` 扩展而非改写公共格式，保证 `orchestrator`、`worker`、`reviewer`、`validation` 四个既有角色的提示词逐字向后兼容。
3. **默认单轮与显式复审例外唯一收口**：`standard-flow.md` 和 `lightweight-flow.md` 均通过引用 `technical-design.md` §7.2 来定义复审例外，后续调整轮次或恢复机制时只需同步修改 `technical-design.md` §7.2 与 `workspace.md` 的状态字段。
