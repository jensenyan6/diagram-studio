# Diagram Studio

[中文](README.md) · English

Diagram Studio is an Agent Skill for project management and the software development lifecycle. Use one CLI to draft, render, and validate diagrams for project planning, requirements, architecture, release, and rollback. Export standard PNGs, hand-drawn PNGs, monochrome line art, and editable Mermaid source.

[![Check Diagram Studio](https://github.com/jensenyan6/diagram-studio/actions/workflows/check.yml/badge.svg?branch=main)](https://github.com/jensenyan6/diagram-studio/actions/workflows/check.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

[Install](#install) · [Quick start](#quick-start) · [Gallery](#gallery) · [Diagram templates](#diagram-templates)

<a href="assets/templates/standard/architecture-business.png"><img src="assets/templates/standard/architecture-business.png" width="640" alt="Standard-style e-commerce business architecture diagram organized by business domain and capability"></a>

## What it does

- **Choose a diagram by the question it answers.** Templates cover system boundaries, architecture, workflows, interactions, data models, and change impact.
- **Choose a format for your document.** Use standard PNGs for formal documentation, hand-drawn PNGs for discussion, monochrome line art for single-color documents, and Mermaid source for editable diagrams.
- **Review each rendered diagram.** Use `deliver` to check the document contract, then inspect the actual output for legibility and layout. Use `--verify` to check an existing receipt. [Review guide (Chinese)](references/quality-gates.md)
- **Render locally.** Your browser renders PNGs and Mermaid previews using the bundled Mermaid and Rough.js libraries.

### Choosing and checking a diagram

For a service that saves a request and publishes an event, choose a runtime view to explain commits and retries, or an interaction view to show publishers and subscribers. Start at the trigger for a single execution. Use the full lifecycle view of runtime architecture when startup, recovery and cleanup matter. Scope each diagram separately. A document contract can [bind a source passage to a node or directed edge](references/document-delivery.md#将正文片段绑定到可见对象).

“Use the architecture diagram’s colors for a sequence diagram” requests one sequence diagram. “Who takes over after a failed release and who checks recovery?” calls for swimlanes. Reuse names and role colors across views and load only the relevant rules.

- `render` checks rendering and supported structural and geometry rules. Supply `--request` to check the selected view. Architecture, flow and state JSON support [optional row layout](references/logical-layout.md). Use `--display-width` to estimate text size at a known column width.
- `deliver` also checks the [document constraints](references/document-delivery.md), including branch membership, checkpoints, visible names and ER fields. A receipt covers only the checks recorded for those files.
- The agent still compares the visible result with the original, corrects errors and reruns the checks. Keep the image and editable source by default. Retain receipts on request and remove a source only when the user finalizes that specific diagram.

## Install

Installing and updating with `npx` requires Node.js. You can also install the skill manually.

| Local environment | Available features |
| --- | --- |
| Python 3 and Chrome Headless Shell, Chrome, Chromium, or Edge are available | Use the built-in PNG renderer, output checks, and Mermaid render validation. Without Node.js, install manually and use the system font fallback for hand-drawn diagrams. |
| Python 3 is unavailable | Once the agent loads the skill, it can still select a diagram type, draft the diagram, and write Mermaid source. Preview that source in a Markdown tool that supports Mermaid. The built-in PNG renderer and automated validation require Python 3. |
| Neither Python 3 nor Node.js is available | Install manually to select diagram types, plan diagrams, and write Mermaid source. |

On Windows, use `py -3` for the Python commands below.

### Install in a specific project directory

Enter the target directory before installing. If prompted for the installation scope, select **Project**. To target a specific agent in that project, add `--agent codex`.

```sh
cd "/path/to/your/project" &&
  npx skills add https://github.com/jensenyan6/diagram-studio --skill diagram-studio
```

### Install manually

1. In the [GitHub repository](https://github.com/jensenyan6/diagram-studio), select **Code → Download ZIP**. Extract the archive and rename the complete directory to `diagram-studio`. Keep `SKILL.md` alongside `scripts/`, `assets/`, and `references/`.
2. Place the directory in the project's skill directory. Use `.agents/skills/diagram-studio/` for Codex or `.claude/skills/diagram-studio/` for Claude Code. See the installation table below for other agents and global paths. Check that `SKILL.md` sits directly inside `diagram-studio/`.
3. Start a new session in that project and ask for the skill by name, for example, “Use diagram-studio to draw a Mermaid flowchart for an order refund.” To update a manual installation, download the new version and replace the installed directory.

<details>
<summary>Global installation, environment checks, and version pinning</summary>

### Install globally for one agent

This example uses Claude Code. For other agents, use the IDs in the table below.

```sh
npx skills add https://github.com/jensenyan6/diagram-studio --skill diagram-studio --global --agent claude-code
```

### Install globally for all supported agents

`--agent '*'` selects the agents that Skills CLI supports for global installation. Leave out `--agent '*'` to let the installer detect agents and prompt for a selection when needed.

```sh
npx skills add https://github.com/jensenyan6/diagram-studio --skill diagram-studio --global --agent '*'
```

For a shared installation, choose **Symlink** when prompted. The global copy lives at `~/.agents/skills/diagram-studio/`. Agents either read it directly or link to it from their own skill directories.

| Agent | `--agent` | Project directory | Global directory |
| --- | --- | --- | --- |
| Codex | `codex` | `.agents/skills/diagram-studio/` | `~/.agents/skills/diagram-studio/` |
| Claude Code | `claude-code` | `.claude/skills/diagram-studio/` | `~/.claude/skills/diagram-studio/` |
| Antigravity | `antigravity` | `.agents/skills/diagram-studio/` | `~/.gemini/config/skills/diagram-studio/` |
| CodeBuddy | `codebuddy` | `.codebuddy/skills/diagram-studio/` | `~/.codebuddy/skills/diagram-studio/` |

**WorkBuddy (macOS / Linux)** can share the global copy through a symlink. Complete the global installation first, then run the commands below. Move any existing installation with the same name aside before linking.

```sh
mkdir -p "$HOME/.workbuddy/skills" &&
  ln -s "$HOME/.agents/skills/diagram-studio" "$HOME/.workbuddy/skills/diagram-studio"
```

### Verify and update

Run `python3 -B scripts/route.py doctor` in the installed skill directory to see the executable and `browser_mode`. On macOS, Windows and Linux, the renderer checks PATH and the Puppeteer and Playwright caches for a dedicated `headless-shell` before falling back to a desktop browser in `desktop-headless` mode. No browser is downloaded automatically.

- Set `DIAGRAM_STUDIO_SHELL_ONLY=1` to disable automatic desktop fallback and avoid flashing icons. A missing shell then produces an error.
- If your AI host provides a Chromium-compatible CLI, set `CHROME` to its executable path. This overrides automatic selection. Invalid paths produce an error. An embedded browser tab alone cannot serve as the CLI.

The optional hand-drawn font is available through `npm ci --prefix vendor --ignore-scripts`. The renderer falls back to system fonts.

#### Batch rendering

PNG checks and screenshots share a browser process within a single command, including batch jobs and template refreshes. Each page loads in an isolated browser context. The browser closes when the command ends.

```sh
python3 -B scripts/route.py batch assets/templates/sources/flow-layout.json assets/templates/sources/sequence.mmd -o diagrams/png
```

The command rejects duplicate output names before rendering. It stops on the first failure and keeps completed images. Put `--style hand` before `batch`, or add `--monochrome`, `--display-width N` or `--keep-receipts` after the sources. Use individual `render` or `deliver` commands for per-request type checks or document contracts.

The renderer tries one restart after a browser crash. Incompatible browsers fall back to separate processes. Set `DIAGRAM_STUDIO_REUSE=0` to disable reuse without changing browser selection.

#### Update

Update a project installation from its project directory. Use `--global` for a global installation.

```sh
npx skills update diagram-studio --project
npx skills update diagram-studio --global
```

Run `npx skills list --global` to see globally installed skills or `npx skills list` to see project installations. During installation, check the CLI's `Source` line. For project installations, `skills-lock.json` should record `jensenyan6/diagram-studio` as the source.

The untagged commands follow the default branch. To pin, upgrade to, or roll back to a specific version, choose a published tag from [Releases](https://github.com/jensenyan6/diagram-studio/releases). If `v1.0.0` has been published, install it with the following command.

```sh
npx skills add jensenyan6/diagram-studio@v1.0.0 --skill diagram-studio
```

</details>

## Quick start

Run these commands from the repository root.

PNGs have 24 px of padding and no decorative border by default. Say “with a border” or pass `--border` to `render` or `deliver`. Use `--no-border` to override a request. System boundaries, swimlanes and table outlines remain visible.

```sh
python3 scripts/route.py render assets/templates/sources/architecture-tech-messaging.json -o architecture.png
python3 scripts/route.py render assets/templates/sources/architecture-tech-messaging.json --monochrome -o architecture-line.png
python3 scripts/route.py --style hand render assets/templates/sources/sequence.mmd -o sequence.png
python3 scripts/route.py render assets/templates/sources/sequence.mmd --format mermaid --preview sequence-preview.svg -o -
```

Use `scaffold` to create an editable copy of a template. Use `deliver` with a [document contract](references/document-delivery.md) to check a diagram before placing it in a document.

```sh
python3 scripts/route.py scaffold architecture-tech -o my-architecture.json
python3 scripts/route.py deliver my-architecture.json --contract contract.json -o final.png --keep-receipts
python3 scripts/route.py deliver my-architecture.json --contract contract.json -o final.png --verify
```

Scaffolding uses Chinese basenames by default, and the PNG inherits the source basename. For an English filename, use `scaffold wbs --name order-fulfillment-wbs`. Put the figure title and caption in the surrounding document.

By default, successful rendering publishes the image and keeps its source. Use `--keep-receipts` when rendering for later verification with `--verify`. To finalize a single diagram, use `--finalize` to remove its source after the PNG is validated and published. [Contract and receipt retention (Chinese)](references/document-delivery.md#复核与留档)

An explicit request such as “draw only a sequence diagram using the architecture diagram’s colors” keeps the requested view. For an unspecified return scenario, use a swimlane for role handoffs, system interaction for requests and events, or a state diagram for refund transitions. Derive the facts from the source material.

Use `scaffold service-interaction-complex` for a multi-service starting point. Structured graphs support optional [logical rows and shared routes](references/logical-layout.md). Pass `--display-width N` to `render` or `deliver` to check readability at the intended column width. Where font metrics are available, text below 12px triggers a warning and text below 10px blocks delivery. Flow and architecture diagrams can share routes for compatible branches and flag locked bends, color inconsistencies and excessive whitespace. Automated checks cover supported geometry and declared constraints. Compare the rendered image with the source material and rerender after corrections.

## Gallery

Select an image for the full-size PNG or open its JSON or MMD source. The approved previews use Chinese labels. Fonts, spacing and borders may vary on render.

[Requirements and planning](#requirements-and-planning) · [Research and analysis](#research-and-analysis) · [Architecture and data](#architecture-and-data) · [Business and system interactions](#business-and-system-interactions) · [Workflows and states](#workflows-and-states) · [Release and operations](#release-and-operations) · [Hand-drawn examples](#hand-drawn-examples)

### Requirements and planning

**User story map · Employee onboarding** · [JSON](assets/templates/sources/story-map.json)

<a href="assets/templates/standard/story-map.png"><img src="assets/templates/standard/story-map.png" width="740" alt="User story map · Employee onboarding"></a>

**Weekly Gantt chart · Order fulfillment rollout** · [JSON](assets/templates/sources/gantt-week.json)

<a href="assets/templates/standard/gantt-week.png"><img src="assets/templates/standard/gantt-week.png" width="720" alt="Weekly Gantt chart · Order fulfillment rollout"></a>

### Research and analysis

**Mind map · Building an enterprise knowledge base** · [JSON](assets/templates/sources/mind-map.json)

<a href="assets/templates/standard/mind-map.png"><img src="assets/templates/standard/mind-map.png" width="700" alt="Mind map · Building an enterprise knowledge base"></a>

**Research roadmap · Improving search relevance** · [JSON](assets/templates/sources/research-roadmap.json)

<a href="assets/templates/standard/research-roadmap.png"><img src="assets/templates/standard/research-roadmap.png" width="620" alt="Research roadmap · Improving search relevance"></a>

### Architecture and data

| **System context · Refunds** · [JSON](assets/templates/sources/system-context.json) | **Change impact · Refund channel changes** · [JSON](assets/templates/sources/change-impact.json) |
| --- | --- |
| <a href="assets/templates/standard/system-context.png"><img src="assets/templates/standard/system-context.png" width="330" alt="System context · Refunds"></a> | <a href="assets/templates/standard/change-impact.png"><img src="assets/templates/standard/change-impact.png" width="380" alt="Change impact · Refund channel changes"></a> |

**Application architecture · E-commerce platform** · [JSON](assets/templates/sources/architecture-application.json)

<a href="assets/templates/standard/architecture-application.png"><img src="assets/templates/standard/architecture-application.png" width="760" alt="Application architecture · E-commerce platform"></a>

**Technical architecture · E-commerce platform** · [JSON](assets/templates/sources/architecture-tech-messaging.json)

<a href="assets/templates/standard/architecture-tech-messaging.png"><img src="assets/templates/standard/architecture-tech-messaging.png" width="760" alt="Technical architecture · E-commerce platform"></a>

**Deployment architecture · Two availability zones** · [JSON](assets/templates/sources/architecture-deploy.json)

<a href="assets/templates/standard/architecture-deploy.png"><img src="assets/templates/standard/architecture-deploy.png" width="720" alt="Deployment architecture · Two availability zones"></a>

**Entity relationships · Orders and line items** · [MMD](assets/templates/sources/entity-relationship.mmd)

<a href="assets/templates/standard/entity-relationship.png"><img src="assets/templates/standard/entity-relationship.png" width="660" alt="Entity relationships · Orders and line items"></a>

### Business and system interactions

**Business interactions · Intercompany settlement** · [JSON](assets/templates/sources/business-interaction-settlement.json)

<a href="assets/templates/standard/business-interaction-settlement.png"><img src="assets/templates/standard/business-interaction-settlement.png" width="700" alt="Business interactions · Intercompany settlement"></a>

**Service interactions · Garment import** · [JSON](assets/templates/sources/service-interaction-import.json)

<a href="assets/templates/standard/service-interaction-import.png"><img src="assets/templates/standard/service-interaction-import.png" width="760" alt="Service interactions · Garment import"></a>

**Multi-service interactions · E-commerce transactions** · [JSON](assets/templates/sources/service-interaction-complex.json)

<a href="assets/templates/standard/service-interaction-complex.png"><img src="assets/templates/standard/service-interaction-complex.png" width="100%" alt="Multi-service interactions · E-commerce transactions"></a>

### Workflows and states

**Swimlane diagram · Returns** · [JSON](assets/templates/sources/swimlane.json)

<a href="assets/templates/standard/swimlane.png"><img src="assets/templates/standard/swimlane.png" width="600" alt="Swimlane diagram · Returns"></a>

**State machine · Order lifecycle** · [JSON](assets/templates/sources/state-machine.json)

<a href="assets/templates/standard/state-machine.png"><img src="assets/templates/standard/state-machine.png" width="740" alt="State machine · Order lifecycle"></a>

### Release and operations

**Release and rollback swimlane · Carrier update rollout** · [JSON](assets/templates/sources/release-swimlane.json)

<a href="assets/templates/standard/release-swimlane.png"><img src="assets/templates/standard/release-swimlane.png" width="560" alt="Release and rollback swimlane · Carrier update rollout"></a>

**Incident timeline · Carrier update backlog** · [JSON](assets/templates/sources/incident-timeline.json)

<a href="assets/templates/standard/incident-timeline.png"><img src="assets/templates/standard/incident-timeline.png" width="760" alt="Incident timeline · Carrier update backlog"></a>

### Hand-drawn examples

| **Flowchart · After-sales claims** · [JSON](assets/templates/sources/flow-layout.json) | **Sequence diagram · Checking claim evidence** · [MMD](assets/templates/sources/sequence.mmd) |
| --- | --- |
| <a href="assets/templates/hand/flow-layout.png"><img src="assets/templates/hand/flow-layout.png" width="260" alt="Flowchart · After-sales claims"></a> | <a href="assets/templates/hand/sequence.png"><img src="assets/templates/hand/sequence.png" width="500" alt="Sequence diagram · Checking claim evidence"></a> |

## Mermaid source and preview

This after-sales architecture diagram renders directly on GitHub. The group marks the system boundary. Solid arrows show requests or writes, and the dashed arrow shows an asynchronous message. Short labels explain the key relationships, and color identifies component roles.

```mermaid
flowchart LR
    Customer["Customer"]
    subgraph AfterSales["After-sales system"]
        Gateway["API gateway"]
        Refund["Refund service"]
        Orders[("After-sales database")]
    end
    Payment["Payment service"]

    Customer -->|Submit request| Gateway
    Gateway --> Refund
    Refund -->|Record request| Orders
    Refund -.->|Send refund request| Payment

    classDef access fill:#E9F1FD,stroke:#7295C4,color:#244D81
    classDef domain fill:#E4F4EE,stroke:#6F9F91,color:#1F5B4E
    classDef external fill:#EDF2F7,stroke:#8799AD,color:#364E67
    class Gateway access
    class Refund,Orders domain
    class Customer,Payment external
    style AfterSales fill:#F4F8FE,stroke:#7295C4,color:#244D81
```

Run the following command from the repository root to extract this example and render its SVG. Inspect the group title, labels, and arrows before sharing the `.mmd` file or Mermaid code block. GitHub and other hosts may lay out the same source differently depending on their Mermaid version. [Authoring rules and more examples (Chinese)](references/mermaid.md)

```sh
python3 scripts/route.py render README.en.md --only 1 --format mermaid --preview architecture-preview.svg -o architecture.mmd
```

Regression tests render the bundled Mermaid templates and examples from both READMEs. Review each diagram at its intended display width before delivery.

## Diagram templates

[Editable sources](assets/templates/sources/) · [Standard previews](assets/templates/standard/) · [Hand-drawn previews](assets/templates/hand/) · [Component guide (中文)](references/semantic-components.md) · [Standard symbols](assets/examples/standard-symbols-gallery.png) · [Component contours](assets/examples/semantic-components-gallery.png)

For visual edits, keep a separate copy of the old source and use `--baseline old.json` with `render` or `deliver` to check captions and relationships. Document contracts can also [require notes and facts](references/document-delivery.md).

**Requirements and planning**

| Diagram | When to use it | Source | Preview |
| --- | --- | --- | --- |
| User story map | Which onboarding steps belong in each release? | [JSON](assets/templates/sources/story-map.json) | [PNG](assets/templates/standard/story-map.png) |
| Use cases | Who can submit or review a claim? | [JSON](assets/templates/sources/use-case.json) | [PNG](assets/templates/standard/use-case.png) |
| Work breakdown structure | How do deliverables break down into work packages? | [JSON](assets/templates/sources/wbs.json) | [PNG](assets/templates/standard/wbs.png) |
| Task dependency network | Which tasks can run in parallel? | [JSON](assets/templates/sources/dependency-network.json) | [PNG](assets/templates/standard/dependency-network.png) |
| Weekly Gantt chart | How do tasks and milestones span weeks? | [JSON](assets/templates/sources/gantt-week.json) | [PNG](assets/templates/standard/gantt-week.png) |
| Daily Gantt chart | When does each task start and finish? | [JSON](assets/templates/sources/gantt-date.json) | [PNG](assets/templates/standard/gantt-date.png) |

**Research and analysis**

| Diagram | When to use it | Source | Preview |
| --- | --- | --- | --- |
| Mind map | Which topics should the knowledge base project cover? | [JSON](assets/templates/sources/mind-map.json) | [PNG](assets/templates/standard/mind-map.png) |
| Research roadmap | How can search experiments share a baseline? | [JSON](assets/templates/sources/research-roadmap.json) | [PNG](assets/templates/standard/research-roadmap.png) |
| Research framework | Which evidence and methods address each question? | [JSON](assets/templates/sources/research-framework.json) | [PNG](assets/templates/standard/research-framework.png) |

**Architecture and data**

| Diagram | When to use it | Source | Preview |
| --- | --- | --- | --- |
| System context | Who interacts with the system across its boundary? | [JSON](assets/templates/sources/system-context.json) | [PNG](assets/templates/standard/system-context.png) |
| Change impact | Which APIs, screens and reports need retesting? | [JSON](assets/templates/sources/change-impact.json) | [PNG](assets/templates/standard/change-impact.png) |
| Business architecture | How are capabilities grouped into domains? | [JSON](assets/templates/sources/architecture-business.json) | [PNG](assets/templates/standard/architecture-business.png) |
| Functional architecture | Which features belong to each user group? | [JSON](assets/templates/sources/architecture-functional.json) | [PNG](assets/templates/standard/architecture-functional.png) |
| System function tree | How do functions break down into subfunctions? | [JSON](assets/templates/sources/functional-tree.json) | [PNG](assets/templates/standard/functional-tree.png) |
| Application architecture | How do channels, applications and external systems interact? | [JSON](assets/templates/sources/architecture-application.json) | [PNG](assets/templates/standard/architecture-application.png) |
| Technical architecture | Which components support each layer from access to storage? | [JSON](assets/templates/sources/architecture-tech-messaging.json) | [PNG](assets/templates/standard/architecture-tech-messaging.png) |
| Solution selection matrix | How do file size and network reliability affect upload strategy? | [JSON](assets/templates/sources/architecture-tech-matrix.json) | [PNG](assets/templates/standard/architecture-tech-matrix.png) |
| Data architecture | Where does data originate and how is it used? | [JSON](assets/templates/sources/architecture-data.json) | [PNG](assets/templates/standard/architecture-data.png) |
| Deployment architecture | How are traffic and database replicas distributed across zones? | [JSON](assets/templates/sources/architecture-deploy.json) | [PNG](assets/templates/standard/architecture-deploy.png) |
| Runtime architecture | How an order service accepts orders, delivers messages reliably and fulfills orders asynchronously | [JSON](assets/templates/sources/architecture-runtime-order.json) | [PNG](assets/templates/standard/architecture-runtime-order.png) |
| ↳ Full lifecycle | How startup leads to request handling, state changes and output, with recovery and resource cleanup on exit | [JSON](assets/templates/sources/architecture-runtime-lifecycle.json) | [PNG](assets/templates/standard/architecture-runtime-lifecycle.png) |
| Agent runtime architecture | How a support agent reasons, calls tools and resumes a session. Include initialization when relevant. | [JSON](assets/templates/sources/architecture-runtime-agent-resume.json) | [PNG](assets/templates/standard/architecture-runtime-agent-resume.png) |
| Entity relationships | How do customers, orders and line items relate? | [MMD](assets/templates/sources/entity-relationship.mmd) | [PNG](assets/templates/standard/entity-relationship.png) |
| Layered architecture scaffold | Start with an unfilled layer structure | [MMD](assets/templates/sources/layered-architecture.mmd) | — |

**Business and system interactions**

| Diagram | When to use it | Source | Preview |
| --- | --- | --- | --- |
| Business interactions · Returns and refunds | How do customers and teams coordinate a return? | [JSON](assets/templates/sources/business-interaction.json) | [PNG](assets/templates/standard/business-interaction.png) |
| Procurement coordination | Who coordinates requests and responses? | [JSON](assets/templates/sources/business-interaction-hub.json) | [PNG](assets/templates/standard/business-interaction-hub.png) |
| Damaged goods returns | How do parties coordinate a return after damage? | [JSON](assets/templates/sources/business-interaction-returns.json) | [PNG](assets/templates/standard/business-interaction-returns.png) |
| Business interactions · Intercompany settlement | What do buyers, suppliers and banks exchange? | [JSON](assets/templates/sources/business-interaction-settlement.json) | [PNG](assets/templates/standard/business-interaction-settlement.png) |
| Cross-company fulfillment | How do organizations coordinate delivery? | [JSON](assets/templates/sources/business-interaction-fulfillment.json) | [PNG](assets/templates/standard/business-interaction-fulfillment.png) |
| Service interactions | How does a queued import report progress and store results? | [JSON](assets/templates/sources/service-interaction-import.json) | [PNG](assets/templates/standard/service-interaction-import.png) |
| Multi-service interactions | How do order, payment, inventory, fulfillment and returns services exchange events? | [JSON](assets/templates/sources/service-interaction-complex.json) | [PNG](assets/templates/standard/service-interaction-complex.png) |
| Knowledge assistant interactions | How does the support assistant call a model, search the knowledge base and read the returns policy? | [JSON](assets/templates/sources/service-interaction-knowledge.json) | [PNG](assets/templates/standard/service-interaction-knowledge.png) |

**Workflows and states**

| Diagram | When to use it | Source | Preview |
| --- | --- | --- | --- |
| Flowchart | What happens when evidence is missing or a claim is rejected? | [JSON](assets/templates/sources/flow-layout.json) | [PNG](assets/templates/standard/flow-layout.png) |
| Sequential workflow | What happens along the normal path? | [JSON](assets/templates/sources/flow-sequence.json) | [PNG](assets/templates/standard/flow-sequence.png) |
| Swimlane diagram | Who handles each step of a return? | [JSON](assets/templates/sources/swimlane.json) | [PNG](assets/templates/standard/swimlane.png) |
| Sequence diagram | When does the service query the order and return the result? | [MMD](assets/templates/sources/sequence.mmd) | [PNG](assets/templates/standard/sequence.png) |
| State machine | Which events complete, close or refund an order? | [JSON](assets/templates/sources/state-machine.json) | [PNG](assets/templates/standard/state-machine.png) |

**Release and operations**

| Diagram | When to use it | Source | Preview |
| --- | --- | --- | --- |
| Release and rollback swimlane | Who approves rollout, rolls back and verifies recovery? | [JSON](assets/templates/sources/release-swimlane.json) | [PNG](assets/templates/standard/release-swimlane.png) |
| Migration and cutover | When can traffic switch and the old channel retire? | [JSON](assets/templates/sources/migration-cutover.json) | [PNG](assets/templates/standard/migration-cutover.png) |
| Incident timeline | When did detection, mitigation and recovery occur? | [JSON](assets/templates/sources/incident-timeline.json) | [PNG](assets/templates/standard/incident-timeline.png) |
| Incident timeline by event order | What was the order of events regardless of elapsed time? | [JSON](assets/templates/sources/incident-timeline-order.json) | [PNG](assets/templates/standard/incident-timeline-order.png) |

## Contributing and license

See the [contribution guide](CONTRIBUTING.md), [release process](RELEASING.md), [changelog](CHANGELOG.md), and [security policy](SECURITY.md). These guides are written in Chinese.

Project content is licensed under the [MIT License](LICENSE). The bundled Mermaid, Rough.js, and optional fonts retain their own licenses. [Third-party notices](THIRD_PARTY_NOTICES.md)
