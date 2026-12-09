# Mochi Coding Flow

[English](./README.md) | [简体中文](./README.zh-CN.md)

**A human-centered software engineering workflow for AI coding—built to keep shipping speed high without losing engineering quality or your mental model of the system.**

![Mochi Coding Flow Overview](./assets/mochi-coding-flow-overview.png)

---

## What Is Mochi Coding Flow?

Mochi Coding Flow is a structured AI-assisted software development workflow packaged as an Agent Skill. Rather than acting as another rigid CLI scaffolding tool, it defines how you and your AI coding agents collaborate across the full lifecycle of a change—from clarifying a rough idea, to designing the system, to orchestrating implementation, verifying it at runtime, and walking through final QA together.

Its goal is simple: **let AI do more of the heavy lifting while making sure you still understand, trust, and own the software you ship.**

---

## The Problem It Solves

Teams using AI coding agents today tend to fall into one of two uncomfortable extremes:

- **Unstructured "Vibe Coding"**: You prompt your way to working code quickly, but the real requirements and trade-offs stay buried in chat history. After twenty modified files, the AI seems to know how the system works, while you no longer do. Maintaining or evolving the code turns into guesswork.
- **Overly Rigid Spec Pipelines**: Every change—no matter how small—is forced through heavy templates, fixed checklists, and ceremonial approval gates. Writing and syncing paperwork begins to feel slower than building the software itself.

Mochi Coding Flow sits deliberately in the middle. It gives complex work enough structure to preserve decisions and enforce real engineering checks, while staying lightweight for routine fixes—and treating **human understanding** as a first-class engineering deliverable, not an afterthought.

---

## Core Design Philosophy

Everything in Mochi Coding Flow rests on three pillars, supported by a deliberately lightweight configuration model.

### 1. Intent Preservation
Code tells you *what* the system does today, not *why* it was built that way. Mochi Coding Flow saves requirements, design decisions, important trade-offs, and post-implementation knowledge as living project assets inside each task workspace. Documents are written as cohesive, readable prose focused on final consensus and real rationale—never raw chat transcripts or bullet-point fragments.

### 2. Quality Assurance
Confidence should come from real verification, not from an agent saying "looks good." Quality checks begin before a single line of code is written: saved technical design docs must meet an implementation-ready standard, and when an independent review method is configured under `execution.doc-review`, an independent `doc-reviewer` automatically runs up to one pre-development review-fix pass by default before coding starts (falling back to a structured self-check when unconfigured) to catch missing details, internal contradictions, and stale codebase assumptions early. During implementation, the workflow combines project conventions, static checks, automated tests, independent code review, and **live runtime walkthroughs**. When tasks grow large, an Orchestrator breaks work into coherent Stages and Tasks so individual Workers stay focused and errors do not silently compound across the codebase.

### 3. Cognitive Maintenance
This is the core idea that shapes the entire workflow: **as AI takes on more design and coding, AI must also take on more responsibility for building and maintaining the human's mental model.** Instead of dumping diffs on you, the agent teaches progressively, explains the reasoning behind recommendations, uses visuals and interactive prototypes where helpful, and actively highlights important mechanics it designed autonomously.

### Natural-Language Configuration + Minimal Scripts
Instead of inventing a proprietary YAML workflow DSL or locking you into a specific coding harness, model, or review tool, Mochi Coding Flow uses **plain natural language** in `~/.mochi-coding-flow/config.json` (split into global `defaults` and per-repository `presets`). You simply state rules like *"use independent worktrees"*, specify a pre-development doc review method under `execution.doc-review`, or define code review cadence under `execution.review` (such as *"run a code review every three stages"*—doc review and code review configs are completely decoupled and never implicitly borrow from each other). The included Python scripts handle only deterministic tasks: reading/writing config, creating task workspaces, and assembling role instructions.

---

## How It Compares to Spec-Kit and OpenSpec

**GitHub Spec-Kit** and **OpenSpec** are both strong representatives of **Spec-Driven Development (SDD)**—workflows centered on writing structured specifications before code is generated. Mochi Coding Flow shares their belief that jumping straight into prompts leads to drift, but it starts from a different center of gravity: **end-to-end human-AI engineering collaboration and cognitive ownership.**

| Dimension | GitHub Spec-Kit | OpenSpec | Mochi Coding Flow |
|---|---|---|---|
| **Primary Focus** | Spec-driven feature scaffolding | Living system specs via delta changes | End-to-end human-AI engineering workflow & cognitive maintenance |
| **Workflow Model** | Fixed linear pipeline (`Constitution → Specify → Plan → Tasks → Implement`) | Configurable YAML artifact DAG (`Propose → Apply → Sync → Archive`) | Dual-track: **Standard Flow** (features/refactors) & **Lightweight Flow** (fixes/enhancements) |
| **Human Involvement** | Reviews and approves spec & plan gates | Reviews proposals and syncs delta specs | **Adjustable L1–L4 collaboration depth** with active cognitive compensation |
| **Execution & Verification** | Focused on spec-to-task generation; execution left mostly to the harness | Focused on change tracking and spec alignment | Built-in **implementation-ready design docs & pre-dev doc review-fix**, **Stage/Task orchestration**, isolated worktrees, independent code review, **live runtime validation**, and **guided human QA** |
| **Configuration Style** | CLI templates & structured project files | YAML schemas & delta spec directories | **Natural-language rules** (user defaults + per-repo presets) + minimal helper scripts |
| **Best Fit** | Greenfield projects wanting strict, uniform spec gates | Brownfield repos maintaining a single living spec manual | Teams & solo builders who want high AI leverage *without* losing architectural understanding or engineering rigor |

In short:
- Choose **Spec-Kit** if you want a strict, repeatable spec-first pipeline with uniform artifacts for every feature.
- Choose **OpenSpec** if your top priority is maintaining a centralized, always-current system specification updated through structured deltas.
- Choose **Mochi Coding Flow** if you want a complete engineering partner that adapts to task complexity, manages multi-agent build and runtime verification, and actively makes sure **you still understand your own system** when the PR is ready.

---

## When to Use It (and When Not To)

Mochi Coding Flow adapts its ceremony to the weight of the task through two flows:

| Task Type | Default Flow | How It Works |
|---|---|---|
| **Feature** (new capabilities) | **Standard Flow** (Default: L2) | Full cycle: intent alignment → product prototype → L1–L4 technical design & pre-dev doc review-fix → orchestrated build & validation → guided human QA. |
| **Refactoring** (structural changes) | **Standard Flow** (Default: L3) | Skips unnecessary UI prototypes; focuses deeply on existing behavior, target architecture, safe migration, and verification. |
| **Bug Fix** | **Lightweight Flow** | If intent is clear, skips upfront ceremony—reproduces, diagnoses, fixes, verifies at runtime, and explains the root cause back to you. |
| **Enhancement / Minor Change** | **Lightweight Flow** | Autonomous analysis, implementation, and checks. Only creates implementation-ready task docs if the change touches L3+ system design (with configured doc review-fix when designing before coding). |

**When you don't need it:** For one-off throwaway scripts, quick throwaway experiments, or trivial edits you can inspect in ten seconds, a direct chat prompt is faster and completely fine.

---

## Understanding Technical Design Levels (L1 – L4)

Not every feature deserves the same depth of technical discussion. You might want to co-design every concurrency edge case in a billing engine, yet gladly let the AI design the database schema for an internal settings page—as long as it explains the key pieces afterward.

Mochi Coding Flow solves this with **four Technical Design Collaboration Levels (L1 to L4)**:

```text
   L4 (Deep)  ─────────▶  L3 (System)  ─────────▶  L2 (Domain, Default)  ─────────▶  L1 (Autonomous)
   ─────────────────────────────────────────────────────────────────────────────────────────────────
   Human Decision Scope:   Wide  ──────────────────────────────────────────────────────▶  Minimal
   AI Autonomous Design:   Narrow  ────────────────────────────────────────────────────▶  Full
   AI Cognitive Sync Duty: Shared  ────────────────────────────────────────────────────▶  Highest
```

Every level follows the same calm rhythm: the AI proposes an outline, then walks through it section by section, weaving together **explanation, recommendation, and rationale**. What changes across levels is **where decisions live** and **how much cognitive compensation the AI owes you**:

| Level | Name | What You & AI Decide Together | What AI Designs Autonomously (with Cognitive Compensation) |
|---|---|---|---|
| **L4** | **Deep Design** | Everything in L3, plus tech stack trade-offs, concurrency, transactions, idempotency, error handling, and underlying framework mechanics. | Local implementation details only. |
| **L3** | **System Design** | Everything in L2, plus database schemas, API contracts, state machines, frontend/backend data flow, async workflows, and deployment topology. | Low-level concurrency, framework internals, and local implementation mechanics. |
| **L2** | **Domain Design** *(Default)* | Product behavior, business rules, domain entities and relationships, module boundaries, business lifecycle, and overall implementation approach. | Schemas, API contracts, technical state machines, async scheduling, and lower-level mechanisms—**proactively explaining the parts that matter for your mental model**. |
| **L1** | **Autonomous Design** | Only product behavior and business rules (already settled in Phase 1). | All technical design decisions—**with the strongest obligation to walk you through how the system works** so nothing becomes a black box. |

**Levels are fluid, not locked.** You can run a feature at **L2** overall, temporarily zoom into **L4** for one tricky payment state machine, and drop back to **L2** for the rest.

### Decoupling Collaboration Depth from Design Doc Granularity

**L1–L4 controls discussion depth and decision ownership—never the completeness of the saved technical design doc.** Even if you collaborate at L1 or L2 to keep conversation lightweight, the technical design doc written to the task workspace must still meet a uniform **implementation-ready design standard**, rather than degrading into meeting notes or a high-level overview:

```text
[1] Requirements & Product  ── Business goals, user flows, interactions, and rules
[2] Domain & Architecture   ── Domain models, module boundaries, responsibilities, and dependencies
[3] Contracts & Specs       ── Data schemas, API/event contracts, and state machines
[4] Engineering Mechanics   ── Tech choices, concurrency, transactions, idempotency, and fallbacks
══════════════════════════════ Core body of an implementation-ready design doc (Layers 1–4) ═══
[5] Codebase Mapping        ── Lightly touched as needed for existing modules & public entry points
[6] Source Implementation   ── Strictly out of bounds (code details belong to coding & implementation.md)
```

When the AI autonomously completes Layers 3 and 4 at lower collaboration levels, it separates the output into two channels: in chat, it distills only the core mechanics worth syncing for your mental model; in the saved doc, it specifies the full design layer—matching Layer 4 engineering depth without textbook framework tutorials, lightly touching Layer 5 integration boundaries when modifying existing systems so implementers do not bypass authoritative entry points, and never drifting into Layer 6 source details. The litmus test is straightforward: **if omitting a detail would cause two senior engineers implementing independently to build incompatible behaviors, schemas, or interfaces, it must be written clearly in the design doc.**

---

## Example: Standard Flow in Action

To see how the pieces fit together, imagine you want to add **Team Invitations & Role-Based Permissions** to an existing web app.

### Phase 1: Requirement & Product Design
You start with a rough prompt: *"Let's add team invitations so workspace admins can invite teammates by email and assign Owner, Admin, or Member roles."*

1. **Intent Alignment**: Instead of immediately editing files, the agent restates the business goal, core concepts (workspace, invitation lifecycle, role hierarchy), and open edge cases (e.g., what happens if an invite expires or an existing user is invited) until you agree.
2. **Interaction Discussion**: Together you walk through the user journey—where admins trigger invites, how pending invites appear, how invitees accept or decline, and what happens when the last Owner tries to leave.
3. **Interactive Prototype**: The agent generates a lightweight HTML prototype inside `<task-dir>/design/` matching your app's visual style so you can inspect the flows and tweak interactions before any backend code exists.
4. **Requirement Docs**: Once confirmed, the agent distills the final consensus and decision rationale into `<task-dir>/docs/`.

### Phase 2: Technical Design (Default: L2 — Domain Design)
The agent announces it will use **L2** and shares a short design outline: *Domain Model → Permission Boundaries → Invitation Lifecycle → Delivery & Security Approach*.

- **Joint Decisions (L2)**: You and the agent agree on the core entities (`Membership`, `Invitation`), the permission matrix across roles, and the invitation states (`Pending → Accepted / Expired / Revoked`).
- **Autonomous Design + Cognitive Compensation**: The agent autonomously designs the database tables and indexes, signed single-use token format, API contracts, concurrency handling, and email retry queue. Because token security and race conditions (an admin revoking while an invitee accepts simultaneously) have high cognitive value, the agent proactively explains those mechanisms clearly—using a simple diagram rather than dumping code.
- **Implementation-Ready Doc & Pre-Dev Doc Review-Fix**: Next, the agent writes an implementation-ready technical design doc covering Layers 1–4 (plus existing permission entry-point boundaries as needed, along with real rationale such as *why* signed hashed tokens were chosen over raw IDs) into `<task-dir>/docs/`. If `execution.doc-review` is configured with an independent review method, it automatically invokes an independent `doc-reviewer` to inspect the doc against the requirements, prototype, and live codebase for up to one review-fix pass by default (fixing autonomous design gaps or factual mismatches directly, while pausing for your decision on anything affecting confirmed requirements or core architecture). When `execution.doc-review` is unconfigured, it skips external tools and runs a structured local self-check instead.
- **Hand-off Gate**: The agent presents the final overall design alongside a concise doc review/self-check summary, then waits for your explicit go-ahead to start building.

### Phase 3: Orchestrated Execution & Quality Assurance
Once you say *"Start building"*, the agent switches into **Orchestrator** mode:

1. **Topology Planning**: It breaks the work into coherent Stages and Tasks (for example, *Stage 1: Schema, Permission Middleware & Invitation Service* → *Stage 2: Admin UI, Acceptance Flow & E2E Wiring*), keeping each Worker's cognitive load clean.
2. **Isolated Execution**: Workers build and unit-test their tasks in isolated Git worktrees so your main workspace stays untouched.
3. **Review & Live Validation**: After stage integration, an independent Reviewer audits the diff according to your natural-language review rules. Then the agent actually boots the app, creates an invite, checks the database and logs, and walks through the real browser flow—fixing any issues it uncovers.
4. **Implementation Knowledge**: The agent writes `<task-dir>/docs/implementation.md`, updates any design docs if reality diverged from the plan, and commits cleanly to the task branch.

### Phase 4: Guided Human QA & Delivery
Instead of saying *"Done, please test it"*, the agent prepares a structured **QA Outline** ordered by real business dependencies:
1. Invite a new email as Member → verify pending list and token link.
2. Accept invite as a new user → verify restricted Member permissions.
3. Promote Member to Admin, then revoke another pending invite.
4. Edge cases: expired link and last-Owner protection.

You decide the pace. For each step, the agent gives you the exact URL, pre-seeded test account, actions to try, and expected behavior. If you spot a UX rough edge, it fixes, re-verifies, and updates the docs. Only when you explicitly approve does it proceed with final Git delivery (PR or merge).

---

## Getting Started

### 1. Install as an Agent Skill
Place or symlink this repository into your agent's skills directory (for example, `~/.gemini/config/skills/mochi-coding-flow` or your harness's equivalent skill path).

### 2. Initialize Configuration (Optional)
User configuration lives outside the skill directory at `~/.mochi-coding-flow/config.json`, so updates never wipe your settings:

```bash
python3 scripts/config.py init
```

On your first task in a repository, the agent will ask where you want to store task assets (e.g., `docs/tasks`) and save a project preset automatically. You can also configure execution preferences in plain language at any time—for example: *"In this project, use independent worktrees, run an independent doc review before coding, and run an independent code review after every stage."*

### 3. Start a Task Naturally
Just talk to your agent in natural language:
- *"Use Mochi Coding Flow to build [feature description]."*
- *"Run a doc review-fix pass on the current task's design docs."*
- *"Start a Lightweight Flow to fix [bug description]."*
- *"Continue our previous Mochi task."*

---

## Repository Structure

```text
mochi-coding-flow/
├── SKILL.md                   # Entry point: core principles, flow routing, and reference index
├── assets/
│   └── mochi-coding-flow-overview.png
├── references/
│   ├── standard-flow.md       # End-to-end workflow for features and refactors
│   ├── lightweight-flow.md    # Streamlined flow for bug fixes and small enhancements
│   ├── requirement-design.md  # Intent alignment, interaction design, and prototypes
│   ├── technical-design.md    # L1–L4 collaboration levels, cognitive compensation, and doc review-fix
│   ├── doc-reviewer.md        # Pre-development independent document review guidelines (doc-reviewer)
│   ├── orchestrator.md        # Stage/Task topology, worktrees, and integration
│   ├── multi-pr.md            # Multi-PR delivery: split, batches, and progress
│   ├── worker.md              # Independent task execution guidelines
│   ├── reviewer.md            # Implementation-phase independent code review guidelines (reviewer)
│   ├── review-walkthrough.md  # User-facing PR review walkthrough
│   ├── validation.md          # Live runtime walkthrough standards
│   ├── qa.md                  # Guided human QA and delivery
│   ├── documentation.md       # Implementation-ready design docs, implementation.md, PR & maintenance rules
│   ├── visualization.md       # Division of labor between visuals and text, and asset management
│   ├── explanation.md         # Explanation starting point, concept introduction, and topic progression
│   ├── configuration.md       # Natural-language user & project config spec (incl. execution.doc-review)
│   ├── workspace.md           # Task workspace layout and context handoff spec
│   └── instruction.md         # Role instruction assembly spec
├── examples/
│   └── discussion/            # Annotated discussion examples and anti-patterns
├── scripts/
│   ├── config.py              # Deterministic config & preset management
│   ├── workspace.py           # Task workspace creation and listing
│   └── get_instruction.py     # Role prompt assembly
└── tests/
    └── test_scripts.py        # Script unit tests
```
