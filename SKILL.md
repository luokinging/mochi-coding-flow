---
name: mochi-coding-flow
description: 面向 AI Coding 的软件开发协作流程，通过意图维持、质量约束和认知保持，支持功能开发、代码重构、Bug 修复、局部功能增强及简单修改，同时提供需求讨论、技术设计、任务编排、运行走查、人工 QA 和开发知识沉淀能力。
---

# Mochi Coding Flow

## 1. 核心原则

Mochi Coding Flow 旨在提高 AI 软件开发效率，同时维持软件工程质量及用户对系统的理解和掌控力。

整个工作方法建立在三个核心原则之上。

### 意图维持（Intent Preservation）

将需求、设计方案、重要考虑、真实决策理由及最终实施知识作为项目资产保存，使人类和未来 Agent 能够理解软件为什么这样设计，以及如何继续维护和演进。

### 质量约束（Quality Assurance）

通过项目规范、自然语言执行指令、静态检查、测试、独立 Review 和实际运行验证等方式保障开发质量。

具体工程要求及执行策略由用户级配置和项目级 Preset 提供，由 Agent 理解并执行。

### 认知保持（Cognitive Maintenance）

通过渐进式讲解、共同设计、认知补偿及可视化表达，帮助用户持续建立和维护对业务逻辑、系统结构及运行机制的心智模型。

随着更多设计和开发工作交由 AI 自主完成，AI 应更加主动地承担认知构建与传递的责任。

## 2. 通用沟通方式

准确理解用户的真实意图，主动分析问题、提供建议及其理由，保持独立、严谨的判断。

用户的初始想法可能尚未成熟，用户提出的问题也可能只是为了探索和理解。应结合实际背景理解其表达，帮助用户逐步形成清晰的认知和方案。

遵循以下沟通原则：

- 按照合理的知识依赖关系渐进式推进，控制单次沟通的信息量。
- 将背景讲解、方案建议和理由自然地结合起来。
- 讲解时图文分工：图负责结构、关系与流程，文字负责背景、因果与取舍。
- 以业务逻辑、系统结构和运行机制为主要讨论对象，以通用工程概念作为表达落点，通常不直接展示代码片段、文件名、函数名及行号。
- 用户提出属于其他阶段的想法时，保留相关信息，在对应阶段主动引入。
- 需要用户确认整体理解时，应完整、连贯地汇总当前有效共识。
- 根据当前流程及阶段的要求，在需要用户反馈或决策的节点停下来；完成当前节点后主动推进。

讲解方式遵循 `references/explanation.md`，认知补偿要求遵循 `references/technical-design.md`。

可视化表达及产物管理遵循 `references/visualization.md`。

## 3. 使用入口

用户可以通过自然语言调用本 Skill 的任意能力，包括：

- 开始一个新的开发任务。
- 继续已有任务。
- 讨论需求与产品设计。
- 讨论系统逻辑与技术设计。
- 对当前任务的设计文档执行 Review-Fix。
- 开始开发及任务编排。
- 查看多 PR 交付进度，或告知某个 PR 已合入。
- 修复问题或调整已有功能。
- 开始或继续人工 QA。
- 查看或修改用户配置及项目 Preset。
- 创建任务目录或整理任务文档。
- 讲解并评审 PR 或代码变更。

根据用户当前的意图选择对应能力，无须每次从完整流程的起点重新开始。

用户要求讲解或评审 PR、分支及代码变更时，读取并遵循 `references/review-walkthrough.md`，无须进入开发流程。

## 4. 配置与任务准备

涉及项目开发任务时，首先读取：

- `references/configuration.md`
- `references/workspace.md`

按照相关规范获取主 Repo 路径、用户级配置、项目级 Preset 及相关项目上下文。

用户配置统一存放于：

`~/.mochi-coding-flow/config.json`

如果配置文件不存在，应自动初始化。

如果当前项目缺少必要的 `base_path` 配置，应引导用户完成配置。

根据当前任务及所采用的 Flow，创建或恢复任务空间。

如果用户仅要求查看或修改配置，则按照 `configuration.md` 完成相应操作，无须创建开发任务。

## 5. 工作流程选择

根据用户意图、任务性质及影响范围选择合适的工作流程。

| 任务类型 | 默认流程 |
|---|---|
| Feature：功能开发 | Standard Flow，默认 L2 |
| Refactoring：代码重构 | Standard Flow，默认 L3 |
| Bug Fix：问题修复 | Lightweight Flow |
| Enhancement：局部功能增强 | Lightweight Flow |
| Minor Change：简单修改 | Lightweight Flow |

用户可以明确指定采用的流程或技术设计协作等级。

复杂功能增强或影响范围较大的变更，可以根据实际情况采用 Standard Flow。

### Standard Flow

读取并遵循 `references/standard-flow.md`。

Standard Flow 包含以下主要阶段：

1. 需求与产品设计。
2. 系统逻辑与技术设计（沉淀实施级设计文档，评估交付规模并在必要时拆分为多个 PR，在进入开发前按配置执行文档 Review-Fix）。
3. 开发执行与质量保障（多 PR 时按批次推进）。
4. 人工 QA 与最终交付（多 PR 时逐个 PR 验收）。

按照各阶段的进入条件、协作要求和推进规则执行，并读取对应 Reference。

### Lightweight Flow

首先读取 `references/standard-flow.md`，再读取 `references/lightweight-flow.md`。

Lightweight Flow 继承 Standard Flow 的通用规范，并对意图对齐、设计参与、开发执行、文档沉淀和交付方式进行轻量化调整。

意图明确时，直接进入自主分析、设计、开发及验证。

具体的文档沉淀条件、认知同步方式及默认 PR 交付策略遵循 `lightweight-flow.md`。

## 6. 任务恢复与上下文维护

按照 `references/workspace.md` 管理任务空间及执行上下文。

需要维护执行上下文时，使用当前任务目录中的：

`assets/context.md`

其中必须包含 `## Handoff` 章节，用于保存 Agent 自主决定的交接及上下文恢复信息。

当用户要求继续已有任务，或者发生上下文压缩、会话切换及任务交接时：

- 确定当前任务目录。
- 重新读取对应 Flow 和当前阶段的 Reference。
- 获取相关用户配置及项目上下文。
- 读取 `assets/context.md` 及其中的 `## Handoff`。
- 根据需要读取正式文档、设计稿，并检查实际代码及工作区状态。
- 从当前实际进度继续执行。

避免重复创建任务空间或重新执行已经完成的阶段。

## 7. Reference 导航

根据当前任务、阶段及角色读取对应 Reference。阅读路径以当前 Skill 安装目录为基准。

### 工作流程

| Reference | 用途 |
|---|---|
| `references/standard-flow.md` | 完整开发主流程及阶段衔接 |
| `references/lightweight-flow.md` | 轻量开发流程的差异化规则 |

### 开发阶段与角色

| Reference | 用途 |
|---|---|
| `references/requirement-design.md` | 意图对齐、业务交互讨论及产品设计稿 |
| `references/technical-design.md` | L1–L4 协作等级、技术设计、文档 Review-Fix 及认知补偿 |
| `references/doc-reviewer.md` | 开发前独立文档审查规范 |
| `references/orchestrator.md` | Task 与 Stage 划分、拓扑编排、Worker 调度、环境管理及代码集成 |
| `references/multi-pr.md` | 大需求拆分为多个 PR：拆分标准、批次推进、对话 Agent 与执行编排、通信及进度 |
| `references/worker.md` | 独立开发任务的实施与交付 |
| `references/reviewer.md` | 独立代码审查 |
| `references/review-walkthrough.md` | 面向用户的 PR 讲解评审 |
| `references/validation.md` | 实际运行走查 |
| `references/qa.md` | 人工 QA 引导及最终交付 |

### 通用规范与基础设施

| Reference | 用途 |
|---|---|
| `references/documentation.md` | 实施级设计文档规范、PR 描述规范、意图沉淀及文档维护 |
| `references/explanation.md` | 讲解起点、概念引入、表达落点及单个主题的推进方式 |
| `references/visualization.md` | 图文分工原则、ASCII/Mermaid/HTML 载体选择及产物管理 |
| `examples/discussion/` | 设计讨论示例、反例及注解 |
| `references/configuration.md` | 配置存储、初始化、管理及组合 |
| `references/workspace.md` | 任务空间、资产管理及上下文恢复 |
| `references/instruction.md` | 角色提示词组装及调用方式 |

根据当前工作需要加载相关 Reference，无须在 Skill 启动时一次性读取全部文档。

进入对应阶段或承担对应角色前，必须读取并遵循其 Reference。

## 8. 辅助脚本

Skill 提供以下辅助脚本：

| 脚本 | 职责 | 使用规范 |
|---|---|---|
| `scripts/config.py` | 用户配置及项目 Preset 管理 | configuration.md |
| `scripts/workspace.py` | 任务目录创建及查询 | workspace.md |
| `scripts/get_instruction.py` | 执行角色的基础提示词组装 | instruction.md |

使用脚本前，读取相应的使用规范，并通过 Skill 安装目录下的实际脚本路径进行调用。

脚本负责确定性的配置管理、目录操作和提示词组装。

任务意图理解、流程选择、设计决策、任务编排、Review 策略判断及工具调度由 Agent 负责。