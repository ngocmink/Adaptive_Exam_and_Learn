# Requirements navigation

Use the hierarchy **Function → Use case → User story → Acceptance criterion → Test case**.

| File | Purpose |
|---|---|
| [01 Business problem](01_BUSINESS_PROBLEM.md) | Why the system exists, scope, Product Vision, business rules and decisions |
| [05 Functions and use cases](05_FUNCTIONS_AND_USE_CASES.md) | Start here for the 8 functional areas and 22 actor/system flows |
| [02 User stories](02_USER_STORIES.md) | 25 stories organized under their function and UC, with explicit AC IDs |
| [06 AC and test index](06_AC_TEST_TRACEABILITY.md) | Forward and reverse lookup across the hierarchy |
| [04 Acceptance tests](04_ACCEPTANCE_TESTS.md) | 55 planned acceptance test cases with fixtures, actions, expectations and AC references |
| [03 Code comparison](03_TRACEABILITY.md) | WBS-to-code traceability, Sprint 1–3 implementation status and defect resolution |

Related project documents on `main`:
- [Product Backlog (25 PBI, 119 SP)](../PRODUCT_BACKLOG.md)
- [Test Plan](../testing/TEST_PLAN.md) · [Test Cases Specification (120 cases)](../testing/TEST_CASES.md) · [Test Scenarios & Data](../testing/TEST_SCENARIOS_AND_DATA.md)

Example: **F-02 → UC-05 → US-07 → US-07.AC2 → TC-16** verifies that reading a PDF checks login and content access before generating a signed URL.

Merged onto `main` in December 2026: all 7 files in `docs/requirements/` are now consolidated on `main`, with `01_BUSINESS_PROBLEM.md`, `02_USER_STORIES.md`, `05_FUNCTIONS_AND_USE_CASES.md`, and `03_TRACEABILITY.md` reconciled against the completed Sprint 1–3 implementation and automated test suite.
