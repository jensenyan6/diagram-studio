# Diagram Studio

[中文](README.md) · English

Diagram Studio is an Agent Skill for drawing diagrams throughout the software development lifecycle. Use one CLI to draft, render, and validate diagrams for requirements, architecture, and delivery. Export standard PNGs, hand-drawn PNGs, monochrome line art, and editable Mermaid source.

[![Check Diagram Studio](https://github.com/jensenyan6/diagram-studio/actions/workflows/check.yml/badge.svg?branch=main)](https://github.com/jensenyan6/diagram-studio/actions/workflows/check.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

<img src="assets/templates/architecture-tech.standard.png" width="900" alt="Technical architecture diagram in the standard style">

## What it does

- **Choose a diagram by the question it answers.** Templates cover system boundaries, architecture, workflows, interactions, data models, and change impact.
- **Choose a format for your document.** Use standard PNGs for formal documentation, hand-drawn PNGs for discussion, monochrome line art for single-color documents, and Mermaid source for editable diagrams.
- **Review each rendered diagram.** Use `deliver` to check the document contract, then inspect the actual output for legibility and layout. Use `--verify` to check an existing receipt. [Review guide (Chinese)](references/quality-gates.md)
- **Render locally.** Your browser renders PNGs and Mermaid previews using the bundled Mermaid and Rough.js libraries.

## Gallery

The PNG examples use Chinese labels. The Mermaid example below uses English labels.

| System context | Technical architecture |
| --- | --- |
| <img src="assets/templates/system-context.standard.png" width="420" alt="System context"> | <img src="assets/templates/architecture-tech.standard.png" width="420" alt="Technical architecture"> |
| **Business architecture** | **Deployment architecture** |
| <img src="assets/templates/architecture-business.standard.png" width="420" alt="Business architecture"> | <img src="assets/templates/architecture-deploy.standard.png" width="420" alt="Deployment architecture"> |

| Branching workflow | Hand-drawn swimlane |
| --- | --- |
| <img src="assets/templates/flow-layout.standard.png" width="420" alt="Branching workflow"> | <img src="assets/templates/swimlane.hand.png" width="420" alt="Hand-drawn swimlane"> |
| **Sequence diagram** | **Business interactions** |
| <img src="assets/templates/sequence.standard.png" width="420" alt="Sequence diagram"> | <img src="assets/templates/business-interaction.standard.png" width="420" alt="Business interactions"> |

| Entity relationships | Change impact |
| --- | --- |
| <img src="assets/templates/entity-relationship.standard.png" width="420" alt="Entity relationships"> | <img src="assets/templates/change-impact.standard.png" width="420" alt="Change impact"> |

| Template | Standard PNG | Hand-drawn PNG |
| --- | --- | --- |
| Technical architecture | <img src="assets/templates/architecture-tech.standard.png" width="300" alt="Technical architecture in the standard style"> | <img src="assets/templates/architecture-tech.hand.png" width="300" alt="Technical architecture in the hand-drawn style"> |
| Branching workflow | <img src="assets/templates/flow-layout.standard.png" width="300" alt="Branching workflow in the standard style"> | <img src="assets/templates/flow-layout.hand.png" width="300" alt="Branching workflow in the hand-drawn style"> |
| Sequence diagram | <img src="assets/templates/sequence.standard.png" width="300" alt="Sequence diagram in the standard style"> | <img src="assets/templates/sequence.hand.png" width="300" alt="Sequence diagram in the hand-drawn style"> |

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

## Install

You need Python 3 and a local installation of Chrome, Chromium, or Edge. The examples use `python3`. On Windows, use `py -3`. Node.js is needed for the Skills CLI and optional font installation.

Run the installer from your project directory.

```sh
npx skills add https://github.com/jensenyan6/diagram-studio --skill diagram-studio
```

The full URL selects the GitHub repository. `--skill diagram-studio` selects the skill within it. Check the CLI's `Source` line to confirm the repository, or list the available skills before installing.

```sh
npx skills add https://github.com/jensenyan6/diagram-studio --list
```

After a project install, check that `skills-lock.json` records `jensenyan6/diagram-studio` as the `source` for `diagram-studio`.

The default scope is the current project, and the installer prompts you to choose an agent. Add `--agent codex` to target Codex or `--agent claude-code` to target Claude Code. Add `--global` to use the skill across projects or `--copy` to copy the files.

| Agent | Project directory | Global directory |
| --- | --- | --- |
| Codex | `.agents/skills/diagram-studio/` | `~/.agents/skills/diagram-studio/` |
| Claude Code | `.claude/skills/diagram-studio/` | `~/.claude/skills/diagram-studio/` |

For example, to install globally for Claude Code:

```sh
npx skills add https://github.com/jensenyan6/diagram-studio --skill diagram-studio --agent claude-code --global
```

Update a project install with `npx skills update diagram-studio --project` or a global install with `npx skills update diagram-studio --global`.

To pin a version, choose a published tag. The command below installs `v1.0.0` once the tag is published. [Releases](https://github.com/jensenyan6/diagram-studio/releases)

```sh
npx skills add https://github.com/jensenyan6/diagram-studio/tree/v1.0.0 --skill diagram-studio
```

Run `python3 scripts/route.py doctor` from the installed skill directory to check the renderer. A project-level Codex install may be at `.agents/skills/diagram-studio/`. If browser detection fails, set `CHROME` to the browser executable. Install the optional hand-drawn font with `npm ci --prefix vendor --ignore-scripts`.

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
python3 scripts/route.py deliver my-architecture.json --contract contract.json -o final.png
python3 scripts/route.py deliver my-architecture.json --contract contract.json -o final.png --verify
```

Rerender after changing the source or output and use `--verify` to check the corresponding receipt.

## Diagram templates

Open a source to adapt the template, or view its PNG output. The layered architecture entry provides a Mermaid scaffold. See the example above for a complete diagram.

| Diagram | Template source | Standard PNG | Hand-drawn PNG |
| --- | --- | --- | --- |
| Use cases | [JSON](assets/templates/use-case.json) | [Preview](assets/templates/use-case.standard.png) | [Preview](assets/templates/use-case.hand.png) |
| System context | [JSON](assets/templates/system-context.json) | [Preview](assets/templates/system-context.standard.png) | [Preview](assets/templates/system-context.hand.png) |
| Change impact | [JSON](assets/templates/change-impact.json) | [Preview](assets/templates/change-impact.standard.png) | [Preview](assets/templates/change-impact.hand.png) |
| Business architecture | [JSON](assets/templates/architecture-business.json) | [Preview](assets/templates/architecture-business.standard.png) | [Preview](assets/templates/architecture-business.hand.png) |
| Functional architecture | [JSON](assets/templates/architecture-functional.json) | [Preview](assets/templates/architecture-functional.standard.png) | [Preview](assets/templates/architecture-functional.hand.png) |
| Application architecture | [JSON](assets/templates/architecture-application.json) | [Preview](assets/templates/architecture-application.standard.png) | [Preview](assets/templates/architecture-application.hand.png) |
| Technical architecture | [JSON](assets/templates/architecture-tech.json) | [Preview](assets/templates/architecture-tech.standard.png) | [Preview](assets/templates/architecture-tech.hand.png) |
| Data architecture | [JSON](assets/templates/architecture-data.json) | [Preview](assets/templates/architecture-data.standard.png) | [Preview](assets/templates/architecture-data.hand.png) |
| Deployment architecture | [JSON](assets/templates/architecture-deploy.json) | [Preview](assets/templates/architecture-deploy.standard.png) | [Preview](assets/templates/architecture-deploy.hand.png) |
| Layered architecture | [Mermaid scaffold](assets/templates/layered-architecture.mmd) | — | — |
| Branching workflow | [JSON](assets/templates/flow-layout.json) | [Preview](assets/templates/flow-layout.standard.png) | [Preview](assets/templates/flow-layout.hand.png) |
| Sequential workflow | [JSON](assets/templates/flow-sequence.json) | [Preview](assets/templates/flow-sequence.standard.png) | [Preview](assets/templates/flow-sequence.hand.png) |
| Swimlane | [JSON](assets/templates/swimlane.json) | [Preview](assets/templates/swimlane.standard.png) | [Preview](assets/templates/swimlane.hand.png) |
| Sequence | [Mermaid](assets/templates/sequence.mmd) | [Preview](assets/templates/sequence.standard.png) | [Preview](assets/templates/sequence.hand.png) |
| Business interactions | [JSON](assets/templates/business-interaction.json) | [Preview](assets/templates/business-interaction.standard.png) | [Preview](assets/templates/business-interaction.hand.png) |
| Service interactions | [JSON](assets/templates/service-interaction.json) | [Preview](assets/templates/service-interaction.standard.png) | [Preview](assets/templates/service-interaction.hand.png) |
| Entity relationships | [Mermaid](assets/templates/entity-relationship.mmd) | [Preview](assets/templates/entity-relationship.standard.png) | — |
| State machine | [Mermaid](assets/templates/state-machine.mmd) | [Preview](assets/templates/state-machine.standard.png) | — |

## Contributing and license

See the [contribution guide](CONTRIBUTING.md), [release process](RELEASING.md), [changelog](CHANGELOG.md), and [security policy](SECURITY.md). These guides are written in Chinese.

Project content is licensed under the [MIT License](LICENSE). The bundled Mermaid, Rough.js, and optional fonts retain their own licenses. [Third-party notices](THIRD_PARTY_NOTICES.md)
