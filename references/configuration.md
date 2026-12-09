# 配置管理规范（Configuration）

## 1. 配置定位

Mochi Coding Flow 提供通用的软件开发工作方法，通过用户级配置和项目级 Preset 适配不同用户、代码仓库、Coding Harness 及开发环境。

配置主要用于提供项目上下文、任务资产存储位置和各个执行角色的自然语言补充指令。

配置管理脚本负责确定性的读取、匹配、修改和保存操作。配置内容的语义理解及具体执行策略由 Agent 负责。

## 2. 配置存储

用户配置统一存放在：

`~/.mochi-coding-flow/config.json`

配置独立于 Skill 安装目录。

无论 Skill 安装在 User Scope 还是 Project Scope，均使用该配置文件，使不同 Coding Harness 能够共享用户配置，并避免 Skill 更新或重新安装时丢失配置。

## 3. 配置结构

配置包含两个层级：

- `defaults`：适用于所有项目的用户级默认配置。
- `presets`：通过主 Repo 路径匹配的项目级配置。

完整配置示例：

```json
{
  "defaults": {
    "context": [],
    "execution": {
      "common": [
        "遵循 lermes skill 的项目开发规范"
      ],
      "orchestrator": [
        "使用当前 Harness 原生 Subagent 作为 Worker",
        "Worker 使用与编排者相同的模型和推理等级",
        "使用独立 Worktree 进行开发"
      ],
      "worker": [
        "编写并运行相关单元测试"
      ],
      "doc-review": [
        "使用 Pigeon Skill 的 Doc Review Preset 进行开发前文档审查"
      ],
      "review": [
        "使用 Pigeon Skill 的 Review Preset",
        "Reviewer 使用 Astra Medium",
        "Worker 不主动发起 Review",
        "编排者每完成三个阶段进行一次 Review"
      ],
      "validation": [
        "优先使用 Ego Lite 进行浏览器走查",
        "Playwright CLI 作为备用"
      ]
    }
  },
  "presets": {
    "clico": {
      "repo": "/projects/Invoke",
      "base_path": "docs/tasks",
      "context": [
        "AGENTS.md",
        "docs/architecture/"
      ],
      "execution": {
        "common": [
          "遵循项目已有的静态检查和测试要求"
        ],
        "orchestrator": [
          "Worktree 存放在 /projects/Invoke-worktrees",
          "保留主工作区 Dogfood 环境",
          "所有 Worktree 的运行端口不得冲突"
        ],
        "worker": [],
        "doc-review": [],
        "review": [],
        "validation": [
          "先走查后端，再走查前端",
          "检查实际数据库、日志和存储数据"
        ]
      }
    }
  }
}
```

## 4. 配置字段

### 4.1 项目识别与存储

- `repo`：主 Repo 的绝对路径，用于识别项目 Preset。
- `base_path`：当前项目存放开发任务资产的基础目录。

`base_path` 支持绝对路径及相对于主 Repo 的路径。

### 4.2 项目上下文

`context` 用于配置需要 Agent 额外读取的文件或目录。

这些路径可以指向项目规范、架构文档、业务资料或其他具有上下文价值的信息。

不限制文件内部的格式及内容结构，由 Agent 根据实际内容理解其作用。

配置管理及提示词组装脚本只提供路径指引，不读取、展开或总结对应文件的正文。

### 4.3 执行补充指令

`execution` 包含以下六类自然语言配置：

| 字段 | 职责 |
|---|---|
| common | 所有相关执行角色共同遵循的补充规则 |
| orchestrator | 编排者职责、Agent 调度、Worktree 及环境管理等补充要求 |
| worker | Worker 开发、测试及任务交付等补充要求 |
| doc-review | 开发前设计文档审查的独立审查方法（工具、Preset、模型）、审查侧重点、修复要求或显式禁用/复审策略 |
| review | 开发阶段代码 Review 策略、触发时机、次数、工具、模型及审查要求 |
| validation | 最终运行走查的工具、执行方式及验证要求 |

每个字段使用字符串数组保存自然语言指令。

用户可以自由描述执行策略、条件和要求。Skill 不对具体模型、Provider、Subagent 工具、文档审查工具、Reviewer 工具、Review 策略、静态检查工具或浏览器工具定义专门的结构化配置字段。

例如，代码 Review 可以按照任务数量、阶段数量、修改性质或风险条件触发，由 Orchestrator 根据自然语言配置和实际执行进度进行判断。

多 PR 交付相关的偏好同样写在 `orchestrator` 中，例如 PR 执行编排的启动方式、单个 PR 的规模上限及统计口径、推送与创建 PR 的时机、CI 等外部检查的等待方式。未配置时使用 `multi-pr.md` 的默认行为。

**`doc-review` 与 `review` 的解耦及兼容规则：**

- **完全解耦、互不隐式借用**：`doc-review` 仅作用于开发前设计文档审查，`review` 仅作用于开发阶段代码审查。两类配置彼此独立，避免代码审查的 Task/Stage 触发频率与修复调度规则干扰开发前文档审查。
- **启用条件与默认轮次**：合并用户级 `doc-review`、项目级 `doc-review` 及当次任务一次性指令后，仅当存在可用的独立文档审查方法且未被显式禁用时，才自动启动独立文档审查，默认最多执行一轮“独立审查 → 核实 → 修复”闭环；除非配置或当次任务明确要求复审，否则修完本轮即结束。当 `doc-review` 为空、缺失或未指定独立文档审查方法时，不主动启动外部审查工具，也不隐式借用代码审查配置，仅由设计方完成本地结构化文档自检。
- **存量配置向后兼容**：老配置文件中缺少 `doc-review` 键时等价于空数组 `[]`，配置读写与指令组装均正常兼容，不强行迁移，也不改变既有代码审查行为。

未配置外部验证或审查工具时，不主动使用对应工具。

## 5. 配置初始化

进入任务流程时，应获取当前主 Repo 路径，并检查配置文件及对应的项目 Preset。

如果用户配置文件不存在，自动初始化配置文件。

如果当前 Repo 尚未配置 Preset，或者 Preset 缺少 `base_path`，应询问用户希望将任务资产存放在哪个目录。

获取用户明确的存储路径后，创建或更新对应的项目 Preset。

除项目识别信息及 `base_path` 外，其他配置均为可选项。首次使用时，无须要求用户逐项填写全部配置。

根据主 Repo 的绝对路径匹配 Preset。不同 Worktree 中执行的 Agent 应使用编排者提供的主 Repo 路径，避免将 Worktree 识别为独立项目。

## 6. 配置组合与优先级

用户级配置与项目级配置采用追加组合的方式。

对于 `context` 和 `execution` 中的自然语言指令，应保留用户级配置与项目级配置，并在提示词中明确其来源。

存在语义冲突时，以项目级配置为准，由 Agent 理解并执行。

例如：

用户级配置：

每完成三个阶段进行一次 Review。

项目级配置：

本项目每完成一个阶段进行一次 Review。

当前项目应按照项目级要求执行。

空数组或缺失的可选字段表示没有额外补充，不会清除其他层级的配置。

如果用户希望某个项目禁用用户级配置中的某项行为，可以在项目级 Preset 中通过自然语言明确说明。

当前任务中用户明确提出的一次性要求，优先适用于本次任务，不自动修改持久化配置。

## 7. 路径解析

- `repo` 使用主 Repo 的绝对路径。
- `base_path` 中的相对路径以主 Repo 为基准解析。
- 项目级 `context` 中的相对路径以主 Repo 为基准解析。
- 用户级 `context` 应使用绝对路径或以 `~/` 开头的路径。
- 生成提示词时，将结构化配置字段中的相关路径解析为绝对路径。

自然语言指令中的路径作为原始指令内容保留，由 Agent 根据语义理解和使用。

配置与路径解析不以 Git Ignore 状态为前提，不修改 `.gitignore`，也不干预项目自身的版本管理策略。

## 8. 配置管理脚本

使用 Skill 安装目录下的 `scripts/config.py` 管理用户配置及项目 Preset。

调用时使用脚本的实际路径。

### 8.1 初始化配置

```bash
python scripts/config.py init
```

当配置文件不存在时创建初始配置。已经存在时保留原有内容。

### 8.2 获取配置

获取用户级配置：

```bash
python scripts/config.py get
```

获取指定项目的配置：

```bash
python scripts/config.py get \
  --repo /projects/Invoke
```

指定 Repo 时，返回对应的项目 Preset 及用户级配置，使 Agent 能够了解当前项目的完整配置。

### 8.3 设置配置

设置或更新项目 Base Path：

```bash
python scripts/config.py set \
  --repo /projects/Invoke \
  --key base_path \
  --value '"docs/tasks"'
```

设置用户级开发前文档 Review 配置：

```bash
python scripts/config.py set \
  --key execution.doc-review \
  --value '["使用 Pigeon Skill 的 Doc Review Preset 进行开发前文档审查"]'
```

设置用户级代码 Review 配置：

```bash
python scripts/config.py set \
  --key execution.review \
  --value '["每完成三个阶段进行一次 Review"]'
```

`--key` 支持通过点号指定嵌套字段。

`--value` 使用合法的 JSON 值。

不提供 `--repo` 时操作用户级配置；提供 `--repo` 时操作对应的项目 Preset。对应 Preset 不存在时，可以创建该 Preset。

`set` 只更新指定字段，保留其他已有配置。

### 8.4 查看项目 Preset

```bash
python scripts/config.py list
```

返回已配置的 Preset 及其关联 Repo。

### 8.5 删除配置

删除用户级指定字段：

```bash
python scripts/config.py remove \
  --key execution.doc-review
```

删除指定项目中的配置字段：

```bash
python scripts/config.py remove \
  --repo /projects/Invoke \
  --key execution.review
```

删除整个项目 Preset：

```bash
python scripts/config.py remove \
  --repo /projects/Invoke
```

删除 Preset 只影响配置文件，不删除项目、任务目录或已有开发资产。

## 9. 自然语言配置管理

用户可以通过自然语言要求 Agent 查看、增加、调整或删除配置。

Agent 需要准确理解用户希望调整的配置层级及具体内容。

例如：

- “以后默认使用 Pigeon 做 Review”：更新用户级 `execution.review` 配置。
- “以后开发前默认用 Pigeon 的 Doc Review Preset 审查设计文档”：更新用户级 `execution.doc-review` 配置。
- “这个项目不做独立文档 Review”：更新项目级 `execution.doc-review` 配置，明确禁用独立文档审查。
- “这个项目每两个阶段 Review 一次”：更新项目级 `execution.review` 配置。
- “这个项目的任务文档放在 docs/tasks”：更新项目级 `base_path`。
- “这次不用 Reviewer”或“这次设计文档修完后再复审一轮”：仅作为当前任务的临时要求，不修改持久化配置。

修改已有自然语言配置前，应读取当前内容，理解用户希望追加、修改还是替换原有指令，再通过脚本保存最终值。

不应因为修改某项配置而丢失其他仍然有效的指令。

## 10. 配置的使用

Agent 根据当前任务所处阶段及执行角色加载相关配置。

开发前独立文档审查与开发执行阶段均通过 `get_instruction` 获取组装后的角色指令，具体调用方式和组装规则遵循 `instruction.md`。

Agent 应结合 Skill 通用规范、用户级配置、项目级配置和当前任务要求，确定实际执行行为。

配置指定的工具或能力不可用时，应说明实际情况，并根据已有配置处理，不擅自替换用户明确指定的工具、模型或执行方式。