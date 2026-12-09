# 执行指令组装规范（Instruction）

## 1. 目标与职责

`get_instruction` 为开发前独立文档审查及开发执行过程中的不同角色提供统一的基础提示词组装能力。

根据当前执行角色、主 Repo 路径、任务目录及额外资料路径，组合以下信息：

- Skill 中对应角色的通用规范。
- 用户级执行配置。
- 项目级 Preset。
- 项目上下文路径。
- 原始任务资料路径。

脚本只负责确定性的配置选择、路径解析和提示词组装。

具体任务分配、Agent 调度、Review 策略理解、工具使用及其他执行决策由 Agent 负责。

## 2. 调用方式

使用 Skill 安装目录下的 `scripts/get_instruction.py`。

调用时使用脚本的实际路径。

```bash
python scripts/get_instruction.py \
  --role worker \
  --repo /projects/Invoke \
  --task-dir /projects/Invoke/docs/tasks/20261203-1630-ads-variant \
  --references /projects/Invoke/design/extra.html
```

### 2.1 参数定义

| 参数 | 必需 | 说明 |
|---|---|---|
| `--role` | 是 | 需要获取指令的角色 |
| `--repo` | 是 | 主 Repo 的绝对路径 |
| `--task-dir` | 否 | 当前开发任务目录的绝对路径 |
| `--references` | 否 | 额外需要读取的文件或目录路径，支持多个路径 |

`--role` 支持：

- `orchestrator`
- `worker`
- `doc-reviewer`
- `reviewer`
- `validation`

Standard Flow 及 `doc-reviewer` 应传入当前任务目录。

Lightweight Flow 在尚未创建任务目录时，可以省略 `--task-dir`，由调用者补充原始需求、Issue 或其他相关资料。

所有角色均使用主 Repo 路径匹配项目 Preset。实际开发、审查及走查使用的 Worktree 路径，由调用者另外补充。

## 3. 角色与指令映射

### 3.1 通用规范

每个角色对应一份主规范 Reference，部分角色会同时注入配套的权威标准 Reference：

| 角色 | Reference |
|---|---|
| orchestrator | `references/orchestrator.md` |
| worker | `references/worker.md` |
| doc-reviewer | `references/doc-reviewer.md`（主规范）、`references/documentation.md`（实施级设计文档权威标准） |
| reviewer | `references/reviewer.md` |
| validation | `references/validation.md` |

生成的提示词必须包含对应 Reference 的绝对路径，并明确要求 Agent 在执行前读取和遵循该文档；其中 `doc-reviewer` 同时注入 `references/doc-reviewer.md` 与 `references/documentation.md` 的绝对路径，确保外部独立文档审查者在任意工作目录下均无需猜测路径即可直接读取两份权威规范。

Reference 正文不直接展开到提示词中。

多 PR 交付中的 PR 执行编排同样使用 `orchestrator` 角色，由对话 Agent 在返回的提示词上追加 PR 范围、`multi-pr.md` 路径及通信目录，具体遵循 `multi-pr.md`。

### 3.2 执行配置

根据角色选择相关执行配置：

| 配置字段 | Orchestrator | Worker | Doc Reviewer | Reviewer | Validation |
|---|---|---|---|---|---|
| common | ✓ | ✓ | ✓ | ✓ | ✓ |
| orchestrator | ✓ | | | | |
| worker | | ✓ | | | |
| doc-review | | | ✓ | | |
| review | ✓ | ✓ | | ✓ | |
| validation | ✓ | | | | ✓ |

`doc-reviewer` 仅加载 `common` 与 `doc-review`，严禁注入 `review`、`orchestrator`、`worker` 或 `validation`，确保开发前文档审查配置与开发阶段代码审查配置完全隔离；同样地，`reviewer` 及其他开发执行角色不会加载 `doc-review`。

Orchestrator 和 Worker 获取 `review` 配置，是为了理解各自是否承担代码 Review 职责及对应的执行策略。

是否发起 Review、何时发起、执行次数及使用何种工具，均由自然语言配置决定。

Orchestrator 获取 `validation` 配置，是为了了解最终运行走查的执行要求，并根据实际情况自行执行或调度其他 Agent。

## 4. 提示词组装规则

### 4.1 配置加载

按照 `configuration.md` 的要求：

- 读取用户级默认配置。
- 根据主 Repo 路径匹配项目级 Preset。
- 根据当前角色选择相关执行配置。
- 保留用户级和项目级自然语言指令，并明确标识其来源。

用户级与项目级配置采用追加组合方式。存在语义冲突时，以项目级配置为准，由 Agent 进行判断。

脚本不解析自然语言指令中的执行策略、条件、工具名称及模型要求。

### 4.2 通用规范与资料路径

对于以下内容，只提供路径及明确的阅读指引：

- 当前角色对应的 Skill Reference（`doc-reviewer` 同时包含 `references/doc-reviewer.md` 与 `references/documentation.md`）。
- 用户级和项目级 `context` 配置指向的文件或目录。
- 当前任务目录中的 `docs/index.md`。
- 当前任务的 `docs/` 和 `design/`。
- 通过 `--references` 提供的额外资料。

自动扫描任务目录时，明确不注入当前任务目录中的 `assets/` 及 `assets/context.md`。对于 `doc-reviewer` 角色且传入 `--task-dir` 时，脚本会在资料组装入口对解析后等于或位于当前任务 `assets/` 目录下的路径执行统一过滤——即使配置中的 `context`（用户级或项目级）或显式传入的 `--references` 中包含当前任务的 `assets/` 路径（无论该路径当前是否存在），脚本也会在组装时统一忽略、不生成阅读指令也不在缺失路径列表中透出，从机制上守住独立文档审查的上下文隔离；其余角色不受此过滤影响。

将相关路径解析为绝对路径，保证不同 Worktree 中的 Agent 能够直接定位资料。

对于尚未创建的可选任务目录或文件，不生成对应的阅读指令。

调用者明确提供但实际不存在的资料路径（不包括 `doc-reviewer` 按上述隔离规则过滤掉的当前任务 `assets/` 路径），应报告其不可用情况，避免静默遗漏重要资料。

不读取、展开、总结或改写这些文档的正文。

### 4.3 组装顺序

生成的基础提示词按照以下顺序组织：

1. 当前角色及对应通用规范的阅读指引。
2. 主 Repo 路径及当前任务目录。
3. 项目上下文路径。
4. 原始任务资料及额外资料路径。
5. 用户级执行补充指令。
6. 项目级执行补充指令。
7. 配置优先级及执行要求。

自然语言配置内容直接拼入提示词，保留原始表达。

没有配置内容的部分可以省略。

## 5. 输出示例

以下为获取 Worker 指令时可能生成的基础提示词。

---

### 角色与通用规范

你是本次开发任务中的 Worker。

开始执行前，必须读取并遵循：

`/path/to/mochi-coding-flow/references/worker.md`

### 项目信息

主 Repo：

`/projects/Invoke`

当前任务目录：

`/projects/Invoke/docs/tasks/20261203-1630-ads-variant`

上述路径同时用于后续调用 `get_instruction`。

### 项目上下文

读取以下资料，了解项目规范及相关背景：

- `/projects/Invoke/AGENTS.md`
- `/projects/Invoke/docs/architecture/`

### 原始任务资料

直接读取本次任务的原始文档及设计稿，获取一手需求与设计信息：

- `/projects/Invoke/docs/tasks/20261203-1630-ads-variant/docs/index.md`
- `/projects/Invoke/docs/tasks/20261203-1630-ads-variant/docs/`
- `/projects/Invoke/docs/tasks/20261203-1630-ads-variant/design/`

### 用户级执行补充指令

**Common**

遵循 lermes Skill 的项目开发规范。

**Worker**

编写并运行相关单元测试。

**Review**

使用 Pigeon Skill 的 Review Preset。

Worker 不需要主动发起 Review。

编排者每完成两个阶段或累计三个未审查任务时，组织一次 Review。

### 项目级执行补充指令

**Common**

遵循项目已有的静态检查及测试要求。

**Worker**

不得影响主工作区正在运行的 Dogfood 环境。

### 执行要求

结合通用规范、用户级配置、项目级配置及调用者补充的具体任务执行。

用户级与项目级配置存在冲突时，遵循项目级配置。当前任务中用户明确提出的一次性要求优先适用于本次任务。

---

以上内容由脚本自动组装，不包含编排者分配的具体开发任务。

## 6. 基础提示词的使用

`get_instruction` 返回的是角色基础提示词。

调用者需要根据实际执行场景追加必要的动态信息，形成最终 Agent Prompt。

### 6.1 Orchestrator

进入开发执行阶段时，获取 `orchestrator` 指令。

读取对应的通用规范、任务文档及项目配置，根据需求开展任务拆分、依赖分析、Stage 划分、拓扑编排及开发环境准备。

结合当前任务中用户提出的一次性执行要求，确定实际开发策略。

### 6.2 Worker

Orchestrator 启动 Worker 前，获取 `worker` 基础指令，并追加：

- 当前 Task 的开发目标及交付要求。
- 任务职责及修改边界。
- 前置依赖及完成情况。
- 必要的实施指导。
- 实际 Worktree 路径及分支。
- 分配的端口及开发环境信息。
- 需要重点阅读的原始资料。

基础提示词中的完整资料路径应予以保留。

编排者提供任务指导，但不应通过重新总结原始需求来替代原始文档。

### 6.3 Doc Reviewer

开发前需要发起独立文档审查时，由设计方调用 `get_instruction`（`--role doc-reviewer --repo <主Repo> --task-dir <任务目录>`）获取基础指令，并追加：

- 本次待审查的设计文档清单及对应关注范围。
- 只读核查现有代码库的边界及主 Repo / 工作目录说明（文档审查者只审不改）。
- 本次审查的特殊要求或当次任务一次性指令。

保持独立文档审查者的视角客观独立，严禁附带此前多轮设计讨论流水账、`assets/context.md` 过程笔记或设计者自我辩护。

按照 `doc-review` 配置指定的工具和方式启动独立文档审查者；默认最多执行一轮，除非配置或当次任务明确要求复审。

### 6.4 Reviewer

需要发起独立代码 Review 时，由发起者获取 `reviewer` 基础指令，并追加：

- 本次 Review 的目标。
- 需要审查的 Task、Stage 或其他变更范围。
- 实际审查的工作目录及分支。
- 明确的 Git Commit 或 Diff 范围。
- 本次审查的特殊要求。

保持 Reviewer 的上下文独立，避免传递大量实现者解释、开发过程及已有审查结论。

按照 Review 配置指定的工具和方式启动 Reviewer。

### 6.5 Validation

进行最终运行走查时，获取 `validation` 指令，并根据实际情况补充：

- 当前集成工作区及分支。
- 实际运行环境、端口及访问地址。
- 本次需要验证的功能范围。
- 必要的测试数据及前置条件。

Orchestrator 可以自行遵循该指令完成走查，也可以根据配置将走查交给独立 Agent。

## 7. 返回结果与异常处理

脚本通过标准输出返回完整的 Markdown 基础提示词。

不创建临时 Prompt 文件，不启动 Agent，不执行代码开发、Review 或运行走查。

如果出现以下情况，应明确报告：

- 角色参数不受支持。
- 主 Repo 路径无效或无法匹配项目配置。
- 配置文件无法读取或格式错误。
- 对应角色的 Reference 不存在。
- 调用者明确指定的任务目录或额外资料不可用。

Agent 根据实际情况解决问题后重新获取指令。

缺少可选执行配置时，仍可生成基础提示词，由 Agent 遵循通用规范和已有要求执行。

## 8. 职责边界

`get_instruction` 负责提供统一、完整且可复用的角色基础指令。

调用者负责补充实际执行所需的动态信息，并按照配置启动对应 Agent。

Agent 负责读取原始资料、理解自然语言要求、自主分析及执行任务。

不在脚本中实现工作流引擎、任务调度器、Review 触发判断、模型选择或工具调用逻辑。