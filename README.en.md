# Diagram Studio

[中文](README.md) · English

Diagram Studio is an Agent Skill for project management and the software development lifecycle. Use one CLI to draft, render, and validate diagrams for project planning, requirements, architecture, release, and rollback. Export standard PNGs, hand-drawn PNGs, monochrome line art, and editable Mermaid source.

[![Check Diagram Studio](https://github.com/jensenyan6/diagram-studio/actions/workflows/check.yml/badge.svg?branch=main)](https://github.com/jensenyan6/diagram-studio/actions/workflows/check.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

[Install](#install) · [Quick start](#quick-start) · [Gallery](#gallery) · [Diagram templates](#diagram-templates)

<a href="assets/templates/architecture-business.standard.png"><img src="assets/templates/architecture-business.standard.png" width="640" alt="Standard-style e-commerce business architecture diagram organized by business domain and capability"></a>

## What it does

- **Choose a diagram by the question it answers.** Templates cover system boundaries, architecture, workflows, interactions, data models, and change impact.
- **Choose a format for your document.** Use standard PNGs for formal documentation, hand-drawn PNGs for discussion, monochrome line art for single-color documents, and Mermaid source for editable diagrams.
- **Review each rendered diagram.** Use `deliver` to check the document contract, then inspect the actual output for legibility and layout. Use `--verify` to check an existing receipt. [Review guide (Chinese)](references/quality-gates.md)
- **Render locally.** Your browser renders PNGs and Mermaid previews using the bundled Mermaid and Rough.js libraries.

## Install

Installation requires Node.js and `npx`. Rendering and validation require Python 3 and a local installation of Chrome, Chromium, or Edge. On Windows, use `py -3` for the Python commands below.

### Install in a specific project directory

Enter the target directory before installing. If prompted for the installation scope, select **Project**. To target a specific agent in that project, add `--agent codex`.

```sh
cd "/path/to/your/project" &&
  npx skills add https://github.com/jensenyan6/diagram-studio --skill diagram-studio
```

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

Run `python3 scripts/route.py doctor` from the installed skill directory to check the renderer. If your browser is not detected, set `CHROME` to its executable path. The optional hand-drawn font is available through `npm ci --prefix vendor --ignore-scripts`. The renderer falls back to system fonts.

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

```sh
python3 scripts/route.py render assets/templates/architecture-tech.json -o architecture.png
python3 scripts/route.py render assets/templates/architecture-tech.json --monochrome -o architecture-line.png
python3 scripts/route.py --style hand render assets/templates/sequence.mmd -o sequence.png
python3 scripts/route.py render assets/templates/sequence.mmd --format mermaid --preview sequence-preview.svg -o -
```

Use `scaffold` to create an editable copy of a template. Use `deliver` with a [document contract](references/document-delivery.md) to check a diagram before placing it in a document.

```sh
python3 scripts/route.py scaffold architecture-tech -o my-architecture.json
python3 scripts/route.py deliver my-architecture.json --contract contract.json -o final.png --keep-receipts
python3 scripts/route.py deliver my-architecture.json --contract contract.json -o final.png --verify
```

Scaffolding uses Chinese basenames by default, and the PNG inherits the source basename. For an English filename, use `scaffold wbs --name order-fulfillment-wbs`. Put the figure title and caption in the surrounding document.

By default, successful rendering publishes the image and keeps its source. Use `--keep-receipts` when rendering for later verification with `--verify`. To finalize a single diagram, use `--finalize` to remove its source after the PNG is validated and published. [Contract and receipt retention (Chinese)](references/document-delivery.md#复核与留档)

## Gallery

The PNG examples use Chinese labels. The Mermaid example below uses English labels.

### Architecture views

| System context | Application architecture |
| --- | --- |
| <img src="assets/templates/system-context.standard.png" width="360" alt="System context"> | <img src="assets/templates/architecture-application.standard.png" width="360" alt="Application architecture"> |
| **E-commerce functional architecture** | **Multi-zone deployment architecture** |
| <a href="assets/templates/architecture-functional.standard.png"><img src="assets/templates/architecture-functional.standard.png" width="360" alt="E-commerce functional architecture showing customer and operator capabilities"></a> | <a href="assets/templates/architecture-deploy.standard.png"><img src="assets/templates/architecture-deploy.standard.png" width="360" alt="Multi-zone deployment showing ingress, application subnets, and data subnets"></a> |

### Workflows and interactions

| Asynchronous import service interactions | Hand-drawn swimlane |
| --- | --- |
| <a href="assets/templates/service-interaction.standard.png"><img src="assets/templates/service-interaction.standard.png" width="360" alt="Asynchronous import service interactions showing the client, task queue, and background worker"></a> | <img src="assets/templates/swimlane.hand.png" width="360" alt="Hand-drawn swimlane"> |

### Standard and hand-drawn styles

Both styles use the same source. Use the standard style for formal documentation and the hand-drawn style for sketches, whiteboards, and discussion drafts.

| Diagram | Standard PNG | Hand-drawn PNG |
| --- | --- | --- |
| **Layered technical architecture** | <a href="assets/templates/architecture-tech.standard.png"><img src="assets/templates/architecture-tech.standard.png" width="320" alt="Layered technical architecture in the standard style"></a> | <a href="assets/templates/architecture-tech.hand.png"><img src="assets/templates/architecture-tech.hand.png" width="320" alt="Layered technical architecture in the hand-drawn style"></a> |
| **After-sales request workflow** | <a href="assets/templates/flow-layout.standard.png"><img src="assets/templates/flow-layout.standard.png" width="320" alt="Branching after-sales request workflow in the standard style"></a> | <a href="assets/templates/flow-layout.hand.png"><img src="assets/templates/flow-layout.hand.png" width="320" alt="Branching after-sales request workflow in the hand-drawn style"></a> |
| **After-sales verification sequence** | <a href="assets/templates/sequence.standard.png"><img src="assets/templates/sequence.standard.png" width="320" alt="After-sales verification sequence in the standard style"></a> | <a href="assets/templates/sequence.hand.png"><img src="assets/templates/sequence.hand.png" width="320" alt="After-sales verification sequence in the hand-drawn style"></a> |

#### Order fulfillment system interactions

Once inventory is reserved, the order management system sends a dispatch order to the warehouse. The carrier reports deliveries and exceptions to the transport management system, which publishes updates to the order management system through an event bus. Solid arrows show direct exchanges. Dashed purple arrows show asynchronous fulfillment events. [Editable JSON source](assets/examples/order-fulfillment-interaction.json)

<a href="assets/examples/order-fulfillment-interaction.png"><img src="assets/examples/order-fulfillment-interaction.png" width="680" alt="Order fulfillment system interaction diagram showing inventory reservation, warehouse and transport handoffs, and fulfillment status updates"></a>

### Data and change impact

| Entity relationships | Change impact |
| --- | --- |
| <img src="assets/templates/entity-relationship.standard.png" width="360" alt="Entity relationships"> | <img src="assets/templates/change-impact.standard.png" width="360" alt="Change impact"> |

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

Open a source to adapt the template, or view its PNG output. The layered architecture entry provides a Mermaid scaffold. See the example above for a complete diagram.

| Diagram | Template source | Standard PNG | Hand-drawn PNG |
| --- | --- | --- | --- |
| Work breakdown structure | [JSON](assets/templates/wbs.json) | [Preview](assets/templates/wbs.standard.png) | [Preview](assets/templates/wbs.hand.png) |
| Weekly Gantt | [JSON](assets/templates/gantt-week.json) | [Preview](assets/templates/gantt-week.standard.png) | [Preview](assets/templates/gantt-week.hand.png) |
| Daily Gantt | [JSON](assets/templates/gantt-date.json) | [Preview](assets/templates/gantt-date.standard.png) | [Preview](assets/templates/gantt-date.hand.png) |
| Task dependency network | [JSON](assets/templates/dependency-network.json) | [Preview](assets/templates/dependency-network.standard.png) | [Preview](assets/templates/dependency-network.hand.png) |
| User story map · Employee self-service onboarding | [JSON](assets/templates/story-map.json) | [Preview](assets/templates/story-map.standard.png) | [Preview](assets/templates/story-map.hand.png) |
| Two-sided mind map · Building an enterprise knowledge base | [JSON](assets/templates/mind-map.json) | [Preview](assets/templates/mind-map.standard.png) | [Preview](assets/templates/mind-map.hand.png) |
| Technical research roadmap · Improving on-site search relevance | [JSON](assets/templates/research-roadmap.json) | [Preview](assets/templates/research-roadmap.standard.png) | [Preview](assets/templates/research-roadmap.hand.png) |
| Three-column research framework | [JSON](assets/templates/research-framework.json) | [Preview](assets/templates/research-framework.standard.png) | [Preview](assets/templates/research-framework.hand.png) |
| Use cases | [JSON](assets/templates/use-case.json) | [Preview](assets/templates/use-case.standard.png) | [Preview](assets/templates/use-case.hand.png) |
| System context | [JSON](assets/templates/system-context.json) | [Preview](assets/templates/system-context.standard.png) | [Preview](assets/templates/system-context.hand.png) |
| Change impact | [JSON](assets/templates/change-impact.json) | [Preview](assets/templates/change-impact.standard.png) | [Preview](assets/templates/change-impact.hand.png) |
| Business architecture | [JSON](assets/templates/architecture-business.json) | [Preview](assets/templates/architecture-business.standard.png) | [Preview](assets/templates/architecture-business.hand.png) |
| Functional architecture | [JSON](assets/templates/architecture-functional.json) | [Preview](assets/templates/architecture-functional.standard.png) | [Preview](assets/templates/architecture-functional.hand.png) |
| System function tree | [JSON](assets/templates/functional-tree.json) | [Preview](assets/templates/functional-tree.standard.png) | [Preview](assets/templates/functional-tree.hand.png) |
| Application architecture | [JSON](assets/templates/architecture-application.json) | [Preview](assets/templates/architecture-application.standard.png) | [Preview](assets/templates/architecture-application.hand.png) |
| Technical architecture | [JSON](assets/templates/architecture-tech.json) | [Preview](assets/templates/architecture-tech.standard.png) | [Preview](assets/templates/architecture-tech.hand.png) |
| Data architecture | [JSON](assets/templates/architecture-data.json) | [Preview](assets/templates/architecture-data.standard.png) | [Preview](assets/templates/architecture-data.hand.png) |
| Deployment architecture | [JSON](assets/templates/architecture-deploy.json) | [Preview](assets/templates/architecture-deploy.standard.png) | [Preview](assets/templates/architecture-deploy.hand.png) |
| Layered architecture | [Mermaid scaffold](assets/templates/layered-architecture.mmd) | — | — |
| Branching workflow | [JSON](assets/templates/flow-layout.json) | [Preview](assets/templates/flow-layout.standard.png) | [Preview](assets/templates/flow-layout.hand.png) |
| Sequential workflow | [JSON](assets/templates/flow-sequence.json) | [Preview](assets/templates/flow-sequence.standard.png) | [Preview](assets/templates/flow-sequence.hand.png) |
| Swimlane | [JSON](assets/templates/swimlane.json) | [Preview](assets/templates/swimlane.standard.png) | [Preview](assets/templates/swimlane.hand.png) |
| Release and rollback swimlane | [JSON](assets/templates/release-swimlane.json) | [Preview](assets/templates/release-swimlane.standard.png) | [Preview](assets/templates/release-swimlane.hand.png) |
| Migration and decommissioning | [JSON](assets/templates/migration-cutover.json) | [Preview](assets/templates/migration-cutover.standard.png) | [Preview](assets/templates/migration-cutover.hand.png) |
| Incident timeline | [JSON](assets/templates/incident-timeline.json) | [Preview](assets/templates/incident-timeline.standard.png) | [Preview](assets/templates/incident-timeline.hand.png) |
| Sequence | [Mermaid](assets/templates/sequence.mmd) | [Preview](assets/templates/sequence.standard.png) | [Preview](assets/templates/sequence.hand.png) |
| Business interactions | [JSON](assets/templates/business-interaction.json) | [Preview](assets/templates/business-interaction.standard.png) | [Preview](assets/templates/business-interaction.hand.png) |
| Service interactions | [JSON](assets/templates/service-interaction.json) | [Preview](assets/templates/service-interaction.standard.png) | [Preview](assets/templates/service-interaction.hand.png) |
| Entity relationships | [Mermaid](assets/templates/entity-relationship.mmd) | [Preview](assets/templates/entity-relationship.standard.png) | — |
| State machine | [JSON](assets/templates/state-machine.json) | [Preview](assets/templates/state-machine.standard.png) | [Preview](assets/templates/state-machine.hand.png) |

## Contributing and license

See the [contribution guide](CONTRIBUTING.md), [release process](RELEASING.md), [changelog](CHANGELOG.md), and [security policy](SECURITY.md). These guides are written in Chinese.

Project content is licensed under the [MIT License](LICENSE). The bundled Mermaid, Rough.js, and optional fonts retain their own licenses. [Third-party notices](THIRD_PARTY_NOTICES.md)
