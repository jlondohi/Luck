# Use of AI Assistance in LUCK

## 1. Purpose

LUCK has been developed with the assistance of AI tools as part of its software
development workflow. This document explains how that assistance is used, what
it covers, and who is responsible for the result, so that users and contributors
can understand how the project is built.

## 2. AI Tools

The project uses **Claude Code**, an AI-assisted development tool, in the
maintainer's development environment.

The AI coding agents that work on LUCK follow written instructions of the
maintainer, which are not published. They cover the project's
language policy, naming conventions, supported platforms, dependency
constraints, security and privacy requirements, and development workflow.

The drawings of the Moon Chase animation, in which Luck chases a ball across the
desktop, were generated with **ChatGPT** (OpenAI), from sketches and prompts
prepared by the maintainer. ChatGPT also drew them again, for a more consistent
character, and drew the poses that join one state of the animation to the next.
The maintainer keeps the prompts, the source images and the scripts that turn them
into animation frames.
ChatGPT contributed the drawings only: the code that plays them, and its tests,
were written for LUCK with Claude Code, under those instructions.

The terms of use of OpenAI that apply to these drawings (published and in force since
January 1, 2026; reviewed on December 20, 2026) assign the output to the user, put no condition
on distributing it and ask for no attribution. They forbid presenting output as made by a
person, which this section avoids. The prepared frames are distributed with LUCK, in
`src/resources/images/moon-chase`, under its license.

## 3. Areas of Assistance

AI assistance has been used, to different degrees and not for every change, in
the following areas:

- **Architecture and technical planning:** analysis of the existing code,
  technical audits, and the planning of tasks.
- **Feature implementation:** proposals and implementations of new behavior,
  following the existing architecture and conventions.
- **Refactoring and maintainability:** localized improvements to structure,
  error handling, and code documentation.
- **Debugging and problem analysis:** investigation of defects, reproduction of
  problems, and evaluation of possible fixes.
- **Documentation:** writing and maintaining technical documentation, guides,
  docstrings, and the development records.
- **Test planning and implementation:** design of automated tests and of the
  completion criteria used to verify tasks.
- **Artwork:** generation of the drawings of the Moon Chase animation. Each
  delivery is checked by a script (size, proportions and transparency) and
  reviewed by the maintainer before it is used.

## 4. Human Responsibility and Review

- AI-generated suggestions and code are subject to human review before they are
  integrated.
- The project maintainer is responsible for accepting, modifying, or rejecting
  every change, and for what is published in the repository.
- AI-generated code is not automatically considered correct, secure, or
  reliable. It is held to the same standards as any other contribution.
- Changes are tested and validated according to the project's development
  requirements: the tests defined for each task are run, and a task is only
  recorded as verified when those tests were actually executed.
- AI tools do not replace engineering judgment or developer responsibility.
  Decisions about architecture, dependencies, platforms, and releases are made
  by the maintainer.

## 5. Transparency

The use of AI assistance is disclosed as part of the project's development
practices, through this document.

The use of AI tools does not change the licensing terms of LUCK, which is
distributed under the [GNU General Public License, version 3 or later](../LICENSE), nor the
obligations that apply to contributions. Contributors remain responsible for
the changes they submit, whether or not they used AI tools to prepare them, and
those changes are reviewed in the same way.
