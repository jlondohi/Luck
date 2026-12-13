---
paths:
  - "src/**/*.py"
  - "tests/**/*.py"
---

# Performance, Concurrency, and Verification

Follow the testing conventions and PyQt6 requirements in the root `CLAUDE.md`.

- Do not assume that code is slow without tracing the path or obtaining measurements.
- For performance recommendations, identify the suspected cost, expected impact, and a way to measure it.
- Protect GUI responsiveness: investigate long-running database, file, and computation tasks for GUI-thread blocking.
- Review thread ownership, cancellation, signal/slot delivery, QObject lifetimes, and cleanup before recommending concurrency changes.
- For large datasets, consider memory usage, pagination, incremental retrieval, and rendering costs.
- Prefer focused regression tests for changed behavior.
- Use existing test infrastructure and conventions before proposing new dependencies.
- Do not weaken, skip, or delete tests merely to make a change pass.
- Distinguish tests that were executed from tests that are proposed or unavailable.
- Never report a test as passed unless it was actually run and its result was observed.
