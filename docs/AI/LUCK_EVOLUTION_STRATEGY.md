# LUCK — Technical Audit and Product Evolution Initiative

## Purpose

This document records the strategic initiative to improve LUCK's technical quality and evolve it into a highly capable environment for data engineers. It is a planning reference, not authorization to modify the codebase.

The root `CLAUDE.md` remains the authoritative source for project-wide development constraints and workflow.

## Product direction

Evolve LUCK beyond a conventional SQL editor or database client while preserving its identity as a focused desktop application for database and data-engineering work.

Prioritize coherent workflows that help users:

- Connect to and understand data sources.
- Explore schemas, metadata, and relationships.
- Develop, inspect, and optimize SQL.
- Explore, profile, compare, and validate data.
- Manage exports and repeatable data operations.
- Develop and monitor transformations and pipelines where technically justified.
- Automate repetitive work.
- Use contextual assistance without compromising privacy or security.

Do not attempt to reproduce the entire feature set of a general-purpose code editor. Identify the specialized workflows where LUCK can offer a better experience.

## Initiative workstreams

### 1. Technical audit

Inspect the actual repository, architecture, execution paths, dependencies, tests, packaging, and documentation. Report evidence-based findings and distinguish confirmed defects from hypotheses and recommendations.

### 2. Language and identifier audit

Find Spanish-language content and classify it as:

- Safe user-interface translation through the existing localization system.
- Internal comments or documentation that can be standardized safely.
- Private identifiers that may be candidates for carefully verified refactoring.
- Public or potentially externally consumed identifiers that must only be reported for developer decision.

Do not automatically rename public or uncertain identifiers.

### 3. Performance and reliability

Investigate responsiveness, database operations, large result sets, exports, memory use, threading, resource lifetimes, and startup/shutdown behavior. Establish measurements where possible before claiming improvements.

### 4. Data-engineering capabilities

Evaluate SQL intelligence, schema exploration, data profiling, data quality, transformation workflows, automation, and pipeline capabilities. Prioritize by user value, feasibility, dependencies, risk, and licensing.

### 5. AI assistance

Explore optional, privacy-conscious assistance for SQL generation and explanation, error diagnosis, schema understanding, query review, data quality, and documentation. Evaluate local and remote approaches, costs, security, and data disclosure before recommending an implementation.

### 6. VS Code interoperability

Investigate a staged integration strategy. Potential approaches include a CLI, documented application services, a local API, inter-process communication, shared workspace conventions, or a VS Code extension. Select an approach only after inspecting the current architecture.

Keep LUCK independently usable. Avoid premature coupling to VS Code.

### 7. Testing and quality

Assess unit, integration, GUI, database, export, regression, and cross-platform testing. Do not claim unexecuted tests passed.

## Prioritization

Use these priority levels:

- **P0 — Critical:** correctness, security, stability, or severe performance issues.
- **P1 — High:** foundational improvements and high-value refinements to existing functionality.
- **P2 — Strategic:** substantial new data-engineering capabilities.
- **P3 — Long-term:** advanced integrations, AI capabilities, automation ecosystems, and VS Code interoperability.

Every roadmap proposal should identify the problem, expected benefit, technical approach, dependencies, complexity, risk, compatibility impact, tests, and acceptance criteria.

## Operating procedure

1. Begin with read-only discovery and analysis.
2. Inspect existing roadmap, audit reports, development documentation, and Git state before proposing work.
3. Do not duplicate existing roadmap tasks or silently change their status.
4. Present findings and a prioritized proposal to the developer in Spanish.
5. Write repository documentation in English.
6. Wait for explicit approval before implementation.
7. Implement approved work incrementally, with focused tests and documentation.
8. Follow the branch, logging, roadmap, and commit requirements in the root `CLAUDE.md`.

## Non-goals and safeguards

- Do not bypass unavailable licenses or paid-service restrictions.
- Do not introduce telemetry or external data transmission without authorization.
- Do not add dependencies without evaluating maintenance, compatibility, licensing, and security.
- Do not perform broad rewrites without evidence and approval.
- Do not break public interfaces for naming consistency.
- Do not treat proposed features as committed roadmap work until the developer approves their inclusion.
