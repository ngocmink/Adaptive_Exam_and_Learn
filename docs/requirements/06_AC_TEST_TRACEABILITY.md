# Acceptance Criterion and Test Traceability Matrix

Hierarchy navigation: [Requirements index](README.md) · [Product Vision & Scope](01_BUSINESS_PROBLEM.md) · [Functions & Use Cases](05_FUNCTIONS_AND_USE_CASES.md) · [User Stories](02_USER_STORIES.md) · [Code Traceability](03_TRACEABILITY.md) · [Acceptance Tests](04_ACCEPTANCE_TESTS.md).

- **Inventory**: **8 Functions (`F-01..F-08`) · 22 Use Cases (`UC-01..UC-22`) · 25 User Stories (`US-01..US-25` / `PBI-01..PBI-25`) · 105 Explicit ACs · 55 Acceptance Test Cases (`TC-01..TC-55`) · 120 Executed Suite Cases (`100` Pytest + `20` UI)**.
- **Baseline**: Updated on `main` (`December 2026`, post-`6cc3e2a` QA fixes and `2d552da` Sprint 3 completion).

---

## 1. Forward Lookup (`Function → Use Case → Story → Acceptance Criterion → Test Case`)

AC definitions are authoritative in [02_USER_STORIES.md](02_USER_STORIES.md); test procedures and outcomes are authoritative in [04_ACCEPTANCE_TESTS.md](04_ACCEPTANCE_TESTS.md).

| Function | Use case | Story | Acceptance criterion | Planned test cases |
|---|---|---|---|---|
| F-01 | [UC-01](05_FUNCTIONS_AND_USE_CASES.md#uc-01) | [US-01](02_USER_STORIES.md#us-01) | [US-01.AC1](02_USER_STORIES.md#us-01-ac1) | [TC-01](04_ACCEPTANCE_TESTS.md#tc-01) |
| F-01 | [UC-01](05_FUNCTIONS_AND_USE_CASES.md#uc-01) | [US-01](02_USER_STORIES.md#us-01) | [US-01.AC2](02_USER_STORIES.md#us-01-ac2) | [TC-02](04_ACCEPTANCE_TESTS.md#tc-02) |
| F-01 | [UC-01](05_FUNCTIONS_AND_USE_CASES.md#uc-01) | [US-01](02_USER_STORIES.md#us-01) | [US-01.AC3](02_USER_STORIES.md#us-01-ac3) | [TC-02](04_ACCEPTANCE_TESTS.md#tc-02) |
| F-01 | [UC-01](05_FUNCTIONS_AND_USE_CASES.md#uc-01) | [US-01](02_USER_STORIES.md#us-01) | [US-01.AC4](02_USER_STORIES.md#us-01-ac4) | [TC-01](04_ACCEPTANCE_TESTS.md#tc-01), [TC-03](04_ACCEPTANCE_TESTS.md#tc-03) |
| F-01 | [UC-02](05_FUNCTIONS_AND_USE_CASES.md#uc-02) | [US-02](02_USER_STORIES.md#us-02) | [US-02.AC1](02_USER_STORIES.md#us-02-ac1) | [TC-04](04_ACCEPTANCE_TESTS.md#tc-04) |
| F-01 | [UC-02](05_FUNCTIONS_AND_USE_CASES.md#uc-02) | [US-02](02_USER_STORIES.md#us-02) | [US-02.AC2](02_USER_STORIES.md#us-02-ac2) | [TC-04](04_ACCEPTANCE_TESTS.md#tc-04) |
| F-01 | [UC-02](05_FUNCTIONS_AND_USE_CASES.md#uc-02) | [US-02](02_USER_STORIES.md#us-02) | [US-02.AC3](02_USER_STORIES.md#us-02-ac3) | [TC-05](04_ACCEPTANCE_TESTS.md#tc-05) |
| F-01 | [UC-02](05_FUNCTIONS_AND_USE_CASES.md#uc-02) | [US-02](02_USER_STORIES.md#us-02) | [US-02.AC4](02_USER_STORIES.md#us-02-ac4) | [TC-04](04_ACCEPTANCE_TESTS.md#tc-04), [TC-05](04_ACCEPTANCE_TESTS.md#tc-05) |
| F-01 | [UC-02](05_FUNCTIONS_AND_USE_CASES.md#uc-02) | [US-03](02_USER_STORIES.md#us-03) | [US-03.AC1](02_USER_STORIES.md#us-03-ac1) | [TC-06](04_ACCEPTANCE_TESTS.md#tc-06) |
| F-01 | [UC-02](05_FUNCTIONS_AND_USE_CASES.md#uc-02) | [US-03](02_USER_STORIES.md#us-03) | [US-03.AC2](02_USER_STORIES.md#us-03-ac2) | [TC-06](04_ACCEPTANCE_TESTS.md#tc-06) |
| F-01 | [UC-02](05_FUNCTIONS_AND_USE_CASES.md#uc-02) | [US-03](02_USER_STORIES.md#us-03) | [US-03.AC3](02_USER_STORIES.md#us-03-ac3) | [TC-06](04_ACCEPTANCE_TESTS.md#tc-06) |
| F-01 | [UC-03](05_FUNCTIONS_AND_USE_CASES.md#uc-03) | [US-04](02_USER_STORIES.md#us-04) | [US-04.AC1](02_USER_STORIES.md#us-04-ac1) | [TC-07](04_ACCEPTANCE_TESTS.md#tc-07) |
| F-01 | [UC-03](05_FUNCTIONS_AND_USE_CASES.md#uc-03) | [US-04](02_USER_STORIES.md#us-04) | [US-04.AC2](02_USER_STORIES.md#us-04-ac2) | [TC-05](04_ACCEPTANCE_TESTS.md#tc-05), [TC-07](04_ACCEPTANCE_TESTS.md#tc-07) |
| F-01 | [UC-03](05_FUNCTIONS_AND_USE_CASES.md#uc-03) | [US-04](02_USER_STORIES.md#us-04) | [US-04.AC3](02_USER_STORIES.md#us-04-ac3) | [TC-35](04_ACCEPTANCE_TESTS.md#tc-35) |
| F-01 | [UC-03](05_FUNCTIONS_AND_USE_CASES.md#uc-03) | [US-04](02_USER_STORIES.md#us-04) | [US-04.AC4](02_USER_STORIES.md#us-04-ac4) | [TC-08](04_ACCEPTANCE_TESTS.md#tc-08) |
| F-02 | [UC-04](05_FUNCTIONS_AND_USE_CASES.md#uc-04) | [US-05](02_USER_STORIES.md#us-05) | [US-05.AC1](02_USER_STORIES.md#us-05-ac1) | [TC-09](04_ACCEPTANCE_TESTS.md#tc-09) |
| F-02 | [UC-04](05_FUNCTIONS_AND_USE_CASES.md#uc-04) | [US-05](02_USER_STORIES.md#us-05) | [US-05.AC2](02_USER_STORIES.md#us-05-ac2) | [TC-10](04_ACCEPTANCE_TESTS.md#tc-10), [TC-11](04_ACCEPTANCE_TESTS.md#tc-11) |
| F-02 | [UC-04](05_FUNCTIONS_AND_USE_CASES.md#uc-04) | [US-05](02_USER_STORIES.md#us-05) | [US-05.AC3](02_USER_STORIES.md#us-05-ac3) | [TC-10](04_ACCEPTANCE_TESTS.md#tc-10) |
| F-02 | [UC-04](05_FUNCTIONS_AND_USE_CASES.md#uc-04) | [US-05](02_USER_STORIES.md#us-05) | [US-05.AC4](02_USER_STORIES.md#us-05-ac4) | [TC-10](04_ACCEPTANCE_TESTS.md#tc-10), [TC-13](04_ACCEPTANCE_TESTS.md#tc-13) |
| F-02 | [UC-04](05_FUNCTIONS_AND_USE_CASES.md#uc-04) | [US-06](02_USER_STORIES.md#us-06) | [US-06.AC1](02_USER_STORIES.md#us-06-ac1) | [TC-12](04_ACCEPTANCE_TESTS.md#tc-12), [TC-14](04_ACCEPTANCE_TESTS.md#tc-14) |
| F-02 | [UC-04](05_FUNCTIONS_AND_USE_CASES.md#uc-04) | [US-06](02_USER_STORIES.md#us-06) | [US-06.AC2](02_USER_STORIES.md#us-06-ac2) | [TC-12](04_ACCEPTANCE_TESTS.md#tc-12) |
| F-02 | [UC-04](05_FUNCTIONS_AND_USE_CASES.md#uc-04) | [US-06](02_USER_STORIES.md#us-06) | [US-06.AC3](02_USER_STORIES.md#us-06-ac3) | [TC-13](04_ACCEPTANCE_TESTS.md#tc-13), [TC-14](04_ACCEPTANCE_TESTS.md#tc-14) |
| F-02 | [UC-04](05_FUNCTIONS_AND_USE_CASES.md#uc-04) | [US-06](02_USER_STORIES.md#us-06) | [US-06.AC4](02_USER_STORIES.md#us-06-ac4) | [TC-13](04_ACCEPTANCE_TESTS.md#tc-13), [TC-24](04_ACCEPTANCE_TESTS.md#tc-24) |
| F-02 | [UC-05](05_FUNCTIONS_AND_USE_CASES.md#uc-05) | [US-07](02_USER_STORIES.md#us-07) | [US-07.AC1](02_USER_STORIES.md#us-07-ac1) | [TC-15](04_ACCEPTANCE_TESTS.md#tc-15) |
| F-02 | [UC-05](05_FUNCTIONS_AND_USE_CASES.md#uc-05) | [US-07](02_USER_STORIES.md#us-07) | [US-07.AC2](02_USER_STORIES.md#us-07-ac2) | [TC-16](04_ACCEPTANCE_TESTS.md#tc-16) |
| F-02 | [UC-05](05_FUNCTIONS_AND_USE_CASES.md#uc-05) | [US-07](02_USER_STORIES.md#us-07) | [US-07.AC3](02_USER_STORIES.md#us-07-ac3) | [TC-17](04_ACCEPTANCE_TESTS.md#tc-17) |
| F-02 | [UC-05](05_FUNCTIONS_AND_USE_CASES.md#uc-05) | [US-07](02_USER_STORIES.md#us-07) | [US-07.AC4](02_USER_STORIES.md#us-07-ac4) | [TC-18](04_ACCEPTANCE_TESTS.md#tc-18) |
| F-02 | [UC-05](05_FUNCTIONS_AND_USE_CASES.md#uc-05) | [US-07](02_USER_STORIES.md#us-07) | [US-07.AC5](02_USER_STORIES.md#us-07-ac5) | [TC-17](04_ACCEPTANCE_TESTS.md#tc-17), [TC-19](04_ACCEPTANCE_TESTS.md#tc-19) |
| F-02 | [UC-06](05_FUNCTIONS_AND_USE_CASES.md#uc-06) | [US-08](02_USER_STORIES.md#us-08) | [US-08.AC1](02_USER_STORIES.md#us-08-ac1) | [TC-20](04_ACCEPTANCE_TESTS.md#tc-20) |
| F-02 | [UC-06](05_FUNCTIONS_AND_USE_CASES.md#uc-06) | [US-08](02_USER_STORIES.md#us-08) | [US-08.AC2](02_USER_STORIES.md#us-08-ac2) | [TC-20](04_ACCEPTANCE_TESTS.md#tc-20) |
| F-02 | [UC-06](05_FUNCTIONS_AND_USE_CASES.md#uc-06) | [US-08](02_USER_STORIES.md#us-08) | [US-08.AC3](02_USER_STORIES.md#us-08-ac3) | [TC-21](04_ACCEPTANCE_TESTS.md#tc-21) |
| F-02 | [UC-06](05_FUNCTIONS_AND_USE_CASES.md#uc-06) | [US-08](02_USER_STORIES.md#us-08) | [US-08.AC4](02_USER_STORIES.md#us-08-ac4) | [TC-20](04_ACCEPTANCE_TESTS.md#tc-20), [TC-21](04_ACCEPTANCE_TESTS.md#tc-21) |
| F-03 | [UC-07](05_FUNCTIONS_AND_USE_CASES.md#uc-07) | [US-09](02_USER_STORIES.md#us-09) | [US-09.AC1](02_USER_STORIES.md#us-09-ac1) | [TC-22](04_ACCEPTANCE_TESTS.md#tc-22) |
| F-03 | [UC-07](05_FUNCTIONS_AND_USE_CASES.md#uc-07) | [US-09](02_USER_STORIES.md#us-09) | [US-09.AC2](02_USER_STORIES.md#us-09-ac2) | [TC-23](04_ACCEPTANCE_TESTS.md#tc-23) |
| F-03 | [UC-07](05_FUNCTIONS_AND_USE_CASES.md#uc-07) | [US-09](02_USER_STORIES.md#us-09) | [US-09.AC3](02_USER_STORIES.md#us-09-ac3) | [TC-22](04_ACCEPTANCE_TESTS.md#tc-22) |
| F-03 | [UC-07](05_FUNCTIONS_AND_USE_CASES.md#uc-07) | [US-09](02_USER_STORIES.md#us-09) | [US-09.AC4](02_USER_STORIES.md#us-09-ac4) | [TC-24](04_ACCEPTANCE_TESTS.md#tc-24), [TC-54](04_ACCEPTANCE_TESTS.md#tc-54) |
| F-03 | [UC-07](05_FUNCTIONS_AND_USE_CASES.md#uc-07) | [US-09](02_USER_STORIES.md#us-09) | [US-09.AC5](02_USER_STORIES.md#us-09-ac5) | [TC-22](04_ACCEPTANCE_TESTS.md#tc-22) |
| F-03 | [UC-08](05_FUNCTIONS_AND_USE_CASES.md#uc-08) | [US-10](02_USER_STORIES.md#us-10) | [US-10.AC1](02_USER_STORIES.md#us-10-ac1) | [TC-25](04_ACCEPTANCE_TESTS.md#tc-25) |
| F-03 | [UC-08](05_FUNCTIONS_AND_USE_CASES.md#uc-08) | [US-10](02_USER_STORIES.md#us-10) | [US-10.AC2](02_USER_STORIES.md#us-10-ac2) | [TC-26](04_ACCEPTANCE_TESTS.md#tc-26) |
| F-03 | [UC-08](05_FUNCTIONS_AND_USE_CASES.md#uc-08) | [US-10](02_USER_STORIES.md#us-10) | [US-10.AC3](02_USER_STORIES.md#us-10-ac3) | [TC-27](04_ACCEPTANCE_TESTS.md#tc-27) |
| F-03 | [UC-08](05_FUNCTIONS_AND_USE_CASES.md#uc-08) | [US-10](02_USER_STORIES.md#us-10) | [US-10.AC4](02_USER_STORIES.md#us-10-ac4) | [TC-27](04_ACCEPTANCE_TESTS.md#tc-27), [TC-38](04_ACCEPTANCE_TESTS.md#tc-38) |
| F-03 | [UC-09](05_FUNCTIONS_AND_USE_CASES.md#uc-09) | [US-11](02_USER_STORIES.md#us-11) | [US-11.AC1](02_USER_STORIES.md#us-11-ac1) | [TC-28](04_ACCEPTANCE_TESTS.md#tc-28) |
| F-03 | [UC-09](05_FUNCTIONS_AND_USE_CASES.md#uc-09) | [US-11](02_USER_STORIES.md#us-11) | [US-11.AC2](02_USER_STORIES.md#us-11-ac2) | [TC-28](04_ACCEPTANCE_TESTS.md#tc-28), [TC-29](04_ACCEPTANCE_TESTS.md#tc-29) |
| F-03 | [UC-09](05_FUNCTIONS_AND_USE_CASES.md#uc-09) | [US-11](02_USER_STORIES.md#us-11) | [US-11.AC3](02_USER_STORIES.md#us-11-ac3) | [TC-29](04_ACCEPTANCE_TESTS.md#tc-29) |
| F-03 | [UC-09](05_FUNCTIONS_AND_USE_CASES.md#uc-09) | [US-11](02_USER_STORIES.md#us-11) | [US-11.AC4](02_USER_STORIES.md#us-11-ac4) | [TC-28](04_ACCEPTANCE_TESTS.md#tc-28), [TC-30](04_ACCEPTANCE_TESTS.md#tc-30) |
| F-03 | [UC-10](05_FUNCTIONS_AND_USE_CASES.md#uc-10) | [US-12](02_USER_STORIES.md#us-12) | [US-12.AC1](02_USER_STORIES.md#us-12-ac1) | [TC-31](04_ACCEPTANCE_TESTS.md#tc-31) |
| F-03 | [UC-10](05_FUNCTIONS_AND_USE_CASES.md#uc-10) | [US-12](02_USER_STORIES.md#us-12) | [US-12.AC2](02_USER_STORIES.md#us-12-ac2) | [TC-31](04_ACCEPTANCE_TESTS.md#tc-31) |
| F-03 | [UC-10](05_FUNCTIONS_AND_USE_CASES.md#uc-10) | [US-12](02_USER_STORIES.md#us-12) | [US-12.AC3](02_USER_STORIES.md#us-12-ac3) | [TC-11](04_ACCEPTANCE_TESTS.md#tc-11), [TC-14](04_ACCEPTANCE_TESTS.md#tc-14) |
| F-03 | [UC-10](05_FUNCTIONS_AND_USE_CASES.md#uc-10) | [US-12](02_USER_STORIES.md#us-12) | [US-12.AC4](02_USER_STORIES.md#us-12-ac4) | [TC-31](04_ACCEPTANCE_TESTS.md#tc-31) |
| F-03 | [UC-10](05_FUNCTIONS_AND_USE_CASES.md#uc-10) | [US-12](02_USER_STORIES.md#us-12) | [US-12.AC5](02_USER_STORIES.md#us-12-ac5) | [TC-31](04_ACCEPTANCE_TESTS.md#tc-31) |
| F-03 | [UC-11](05_FUNCTIONS_AND_USE_CASES.md#uc-11) | [US-25](02_USER_STORIES.md#us-25) | [US-25.AC1](02_USER_STORIES.md#us-25-ac1) | [TC-25](04_ACCEPTANCE_TESTS.md#tc-25), [TC-51](04_ACCEPTANCE_TESTS.md#tc-51) |
| F-03 | [UC-11](05_FUNCTIONS_AND_USE_CASES.md#uc-11) | [US-25](02_USER_STORIES.md#us-25) | [US-25.AC2](02_USER_STORIES.md#us-25-ac2) | [TC-28](04_ACCEPTANCE_TESTS.md#tc-28), [TC-51](04_ACCEPTANCE_TESTS.md#tc-51) |
| F-03 | [UC-11](05_FUNCTIONS_AND_USE_CASES.md#uc-11) | [US-25](02_USER_STORIES.md#us-25) | [US-25.AC3](02_USER_STORIES.md#us-25-ac3) | [TC-15](04_ACCEPTANCE_TESTS.md#tc-15), [TC-31](04_ACCEPTANCE_TESTS.md#tc-31), [TC-51](04_ACCEPTANCE_TESTS.md#tc-51) |
| F-03 | [UC-11](05_FUNCTIONS_AND_USE_CASES.md#uc-11) | [US-25](02_USER_STORIES.md#us-25) | [US-25.AC4](02_USER_STORIES.md#us-25-ac4) | [TC-51](04_ACCEPTANCE_TESTS.md#tc-51) |
| F-03 | [UC-11](05_FUNCTIONS_AND_USE_CASES.md#uc-11) | [US-25](02_USER_STORIES.md#us-25) | [US-25.AC5](02_USER_STORIES.md#us-25-ac5) | [TC-55](04_ACCEPTANCE_TESTS.md#tc-55) |
| F-04 | [UC-12](05_FUNCTIONS_AND_USE_CASES.md#uc-12) | [US-13](02_USER_STORIES.md#us-13) | [US-13.AC1](02_USER_STORIES.md#us-13-ac1) | [TC-32](04_ACCEPTANCE_TESTS.md#tc-32) |
| F-04 | [UC-12](05_FUNCTIONS_AND_USE_CASES.md#uc-12) | [US-13](02_USER_STORIES.md#us-13) | [US-13.AC2](02_USER_STORIES.md#us-13-ac2) | [TC-33](04_ACCEPTANCE_TESTS.md#tc-33) |
| F-04 | [UC-12](05_FUNCTIONS_AND_USE_CASES.md#uc-12) | [US-13](02_USER_STORIES.md#us-13) | [US-13.AC3](02_USER_STORIES.md#us-13-ac3) | [TC-35](04_ACCEPTANCE_TESTS.md#tc-35), [TC-42](04_ACCEPTANCE_TESTS.md#tc-42) |
| F-04 | [UC-12](05_FUNCTIONS_AND_USE_CASES.md#uc-12) | [US-13](02_USER_STORIES.md#us-13) | [US-13.AC4](02_USER_STORIES.md#us-13-ac4) | [TC-32](04_ACCEPTANCE_TESTS.md#tc-32) |
| F-04 | [UC-13](05_FUNCTIONS_AND_USE_CASES.md#uc-13) | [US-14](02_USER_STORIES.md#us-14) | [US-14.AC1](02_USER_STORIES.md#us-14-ac1) | [TC-33](04_ACCEPTANCE_TESTS.md#tc-33), [TC-34](04_ACCEPTANCE_TESTS.md#tc-34) |
| F-04 | [UC-13](05_FUNCTIONS_AND_USE_CASES.md#uc-13) | [US-14](02_USER_STORIES.md#us-14) | [US-14.AC2](02_USER_STORIES.md#us-14-ac2) | [TC-33](04_ACCEPTANCE_TESTS.md#tc-33) |
| F-04 | [UC-13](05_FUNCTIONS_AND_USE_CASES.md#uc-13) | [US-14](02_USER_STORIES.md#us-14) | [US-14.AC3](02_USER_STORIES.md#us-14-ac3) | [TC-34](04_ACCEPTANCE_TESTS.md#tc-34) |
| F-04 | [UC-13](05_FUNCTIONS_AND_USE_CASES.md#uc-13) | [US-14](02_USER_STORIES.md#us-14) | [US-14.AC4](02_USER_STORIES.md#us-14-ac4) | [TC-39](04_ACCEPTANCE_TESTS.md#tc-39), [TC-35](04_ACCEPTANCE_TESTS.md#tc-35) |
| F-04 | [UC-14](05_FUNCTIONS_AND_USE_CASES.md#uc-14) | [US-15](02_USER_STORIES.md#us-15) | [US-15.AC1](02_USER_STORIES.md#us-15-ac1) | [TC-32](04_ACCEPTANCE_TESTS.md#tc-32), [TC-36](04_ACCEPTANCE_TESTS.md#tc-36) |
| F-04 | [UC-14](05_FUNCTIONS_AND_USE_CASES.md#uc-14) | [US-15](02_USER_STORIES.md#us-15) | [US-15.AC2](02_USER_STORIES.md#us-15-ac2) | [TC-36](04_ACCEPTANCE_TESTS.md#tc-36) |
| F-04 | [UC-14](05_FUNCTIONS_AND_USE_CASES.md#uc-14) | [US-15](02_USER_STORIES.md#us-15) | [US-15.AC3](02_USER_STORIES.md#us-15-ac3) | [TC-37](04_ACCEPTANCE_TESTS.md#tc-37), [TC-39](04_ACCEPTANCE_TESTS.md#tc-39) |
| F-04 | [UC-14](05_FUNCTIONS_AND_USE_CASES.md#uc-14) | [US-15](02_USER_STORIES.md#us-15) | [US-15.AC4](02_USER_STORIES.md#us-15-ac4) | [TC-39](04_ACCEPTANCE_TESTS.md#tc-39) |
| F-04 | [UC-15](05_FUNCTIONS_AND_USE_CASES.md#uc-15) | [US-16](02_USER_STORIES.md#us-16) | [US-16.AC1](02_USER_STORIES.md#us-16-ac1) | [TC-40](04_ACCEPTANCE_TESTS.md#tc-40), [TC-41](04_ACCEPTANCE_TESTS.md#tc-41) |
| F-04 | [UC-15](05_FUNCTIONS_AND_USE_CASES.md#uc-15) | [US-16](02_USER_STORIES.md#us-16) | [US-16.AC2](02_USER_STORIES.md#us-16-ac2) | [TC-42](04_ACCEPTANCE_TESTS.md#tc-42) |
| F-04 | [UC-15](05_FUNCTIONS_AND_USE_CASES.md#uc-15) | [US-16](02_USER_STORIES.md#us-16) | [US-16.AC3](02_USER_STORIES.md#us-16-ac3) | [TC-40](04_ACCEPTANCE_TESTS.md#tc-40), [TC-41](04_ACCEPTANCE_TESTS.md#tc-41) |
| F-04 | [UC-15](05_FUNCTIONS_AND_USE_CASES.md#uc-15) | [US-16](02_USER_STORIES.md#us-16) | [US-16.AC4](02_USER_STORIES.md#us-16-ac4) | [TC-40](04_ACCEPTANCE_TESTS.md#tc-40), [TC-43](04_ACCEPTANCE_TESTS.md#tc-43) |
| F-04 | [UC-15](05_FUNCTIONS_AND_USE_CASES.md#uc-15) | [US-16](02_USER_STORIES.md#us-16) | [US-16.AC5](02_USER_STORIES.md#us-16-ac5) | [TC-40](04_ACCEPTANCE_TESTS.md#tc-40), [TC-41](04_ACCEPTANCE_TESTS.md#tc-41), [TC-30](04_ACCEPTANCE_TESTS.md#tc-30) |
| F-04 | [UC-15](05_FUNCTIONS_AND_USE_CASES.md#uc-15) | [US-17](02_USER_STORIES.md#us-17) | [US-17.AC1](02_USER_STORIES.md#us-17-ac1) | [TC-43](04_ACCEPTANCE_TESTS.md#tc-43) |
| F-04 | [UC-15](05_FUNCTIONS_AND_USE_CASES.md#uc-15) | [US-17](02_USER_STORIES.md#us-17) | [US-17.AC2](02_USER_STORIES.md#us-17-ac2) | [TC-43](04_ACCEPTANCE_TESTS.md#tc-43) |
| F-04 | [UC-15](05_FUNCTIONS_AND_USE_CASES.md#uc-15) | [US-17](02_USER_STORIES.md#us-17) | [US-17.AC3](02_USER_STORIES.md#us-17-ac3) | [TC-39](04_ACCEPTANCE_TESTS.md#tc-39), [TC-43](04_ACCEPTANCE_TESTS.md#tc-43) |
| F-05 | [UC-16](05_FUNCTIONS_AND_USE_CASES.md#uc-16) | [US-18](02_USER_STORIES.md#us-18) | [US-18.AC1](02_USER_STORIES.md#us-18-ac1) | [TC-40](04_ACCEPTANCE_TESTS.md#tc-40), [TC-44](04_ACCEPTANCE_TESTS.md#tc-44) |
| F-05 | [UC-16](05_FUNCTIONS_AND_USE_CASES.md#uc-16) | [US-18](02_USER_STORIES.md#us-18) | [US-18.AC2](02_USER_STORIES.md#us-18-ac2) | [TC-44](04_ACCEPTANCE_TESTS.md#tc-44) |
| F-05 | [UC-16](05_FUNCTIONS_AND_USE_CASES.md#uc-16) | [US-18](02_USER_STORIES.md#us-18) | [US-18.AC3](02_USER_STORIES.md#us-18-ac3) | [TC-32](04_ACCEPTANCE_TESTS.md#tc-32), [TC-44](04_ACCEPTANCE_TESTS.md#tc-44) |
| F-05 | [UC-16](05_FUNCTIONS_AND_USE_CASES.md#uc-16) | [US-18](02_USER_STORIES.md#us-18) | [US-18.AC4](02_USER_STORIES.md#us-18-ac4) | [TC-35](04_ACCEPTANCE_TESTS.md#tc-35), [TC-44](04_ACCEPTANCE_TESTS.md#tc-44) |
| F-05 | [UC-16](05_FUNCTIONS_AND_USE_CASES.md#uc-16) | [US-18](02_USER_STORIES.md#us-18) | [US-18.AC5](02_USER_STORIES.md#us-18-ac5) | [TC-38](04_ACCEPTANCE_TESTS.md#tc-38) |
| F-05 | [UC-17](05_FUNCTIONS_AND_USE_CASES.md#uc-17) | [US-19](02_USER_STORIES.md#us-19) | [US-19.AC1](02_USER_STORIES.md#us-19-ac1) | [TC-45](04_ACCEPTANCE_TESTS.md#tc-45) |
| F-05 | [UC-17](05_FUNCTIONS_AND_USE_CASES.md#uc-17) | [US-19](02_USER_STORIES.md#us-19) | [US-19.AC2](02_USER_STORIES.md#us-19-ac2) | [TC-45](04_ACCEPTANCE_TESTS.md#tc-45) |
| F-05 | [UC-17](05_FUNCTIONS_AND_USE_CASES.md#uc-17) | [US-19](02_USER_STORIES.md#us-19) | [US-19.AC3](02_USER_STORIES.md#us-19-ac3) | [TC-45](04_ACCEPTANCE_TESTS.md#tc-45) |
| F-05 | [UC-17](05_FUNCTIONS_AND_USE_CASES.md#uc-17) | [US-19](02_USER_STORIES.md#us-19) | [US-19.AC4](02_USER_STORIES.md#us-19-ac4) | [TC-45](04_ACCEPTANCE_TESTS.md#tc-45) |
| F-06 | [UC-18](05_FUNCTIONS_AND_USE_CASES.md#uc-18) | [US-21](02_USER_STORIES.md#us-21) | [US-21.AC1](02_USER_STORIES.md#us-21-ac1) | [TC-47](04_ACCEPTANCE_TESTS.md#tc-47) |
| F-06 | [UC-18](05_FUNCTIONS_AND_USE_CASES.md#uc-18) | [US-21](02_USER_STORIES.md#us-21) | [US-21.AC2](02_USER_STORIES.md#us-21-ac2) | [TC-47](04_ACCEPTANCE_TESTS.md#tc-47) |
| F-06 | [UC-18](05_FUNCTIONS_AND_USE_CASES.md#uc-18) | [US-21](02_USER_STORIES.md#us-21) | [US-21.AC3](02_USER_STORIES.md#us-21-ac3) | [TC-47](04_ACCEPTANCE_TESTS.md#tc-47) |
| F-06 | [UC-18](05_FUNCTIONS_AND_USE_CASES.md#uc-18) | [US-21](02_USER_STORIES.md#us-21) | [US-21.AC4](02_USER_STORIES.md#us-21-ac4) | [TC-47](04_ACCEPTANCE_TESTS.md#tc-47) |
| F-06 | [UC-19](05_FUNCTIONS_AND_USE_CASES.md#uc-19) | [US-22](02_USER_STORIES.md#us-22) | [US-22.AC1](02_USER_STORIES.md#us-22-ac1) | [TC-48](04_ACCEPTANCE_TESTS.md#tc-48) |
| F-06 | [UC-19](05_FUNCTIONS_AND_USE_CASES.md#uc-19) | [US-22](02_USER_STORIES.md#us-22) | [US-22.AC2](02_USER_STORIES.md#us-22-ac2) | [TC-48](04_ACCEPTANCE_TESTS.md#tc-48) |
| F-06 | [UC-19](05_FUNCTIONS_AND_USE_CASES.md#uc-19) | [US-22](02_USER_STORIES.md#us-22) | [US-22.AC3](02_USER_STORIES.md#us-22-ac3) | [TC-48](04_ACCEPTANCE_TESTS.md#tc-48) |
| F-06 | [UC-19](05_FUNCTIONS_AND_USE_CASES.md#uc-19) | [US-22](02_USER_STORIES.md#us-22) | [US-22.AC4](02_USER_STORIES.md#us-22-ac4) | [TC-48](04_ACCEPTANCE_TESTS.md#tc-48) |
| F-07 | [UC-20](05_FUNCTIONS_AND_USE_CASES.md#uc-20) | [US-20](02_USER_STORIES.md#us-20) | [US-20.AC1](02_USER_STORIES.md#us-20-ac1) | [TC-46](04_ACCEPTANCE_TESTS.md#tc-46) |
| F-07 | [UC-20](05_FUNCTIONS_AND_USE_CASES.md#uc-20) | [US-20](02_USER_STORIES.md#us-20) | [US-20.AC2](02_USER_STORIES.md#us-20-ac2) | [TC-46](04_ACCEPTANCE_TESTS.md#tc-46) |
| F-07 | [UC-20](05_FUNCTIONS_AND_USE_CASES.md#uc-20) | [US-20](02_USER_STORIES.md#us-20) | [US-20.AC3](02_USER_STORIES.md#us-20-ac3) | [TC-46](04_ACCEPTANCE_TESTS.md#tc-46) |
| F-07 | [UC-20](05_FUNCTIONS_AND_USE_CASES.md#uc-20) | [US-20](02_USER_STORIES.md#us-20) | [US-20.AC4](02_USER_STORIES.md#us-20-ac4) | [TC-46](04_ACCEPTANCE_TESTS.md#tc-46) |
| F-07 | [UC-21](05_FUNCTIONS_AND_USE_CASES.md#uc-21) | [US-23](02_USER_STORIES.md#us-23) | [US-23.AC1](02_USER_STORIES.md#us-23-ac1) | [TC-49](04_ACCEPTANCE_TESTS.md#tc-49) |
| F-07 | [UC-21](05_FUNCTIONS_AND_USE_CASES.md#uc-21) | [US-23](02_USER_STORIES.md#us-23) | [US-23.AC2](02_USER_STORIES.md#us-23-ac2) | [TC-49](04_ACCEPTANCE_TESTS.md#tc-49) |
| F-07 | [UC-21](05_FUNCTIONS_AND_USE_CASES.md#uc-21) | [US-23](02_USER_STORIES.md#us-23) | [US-23.AC3](02_USER_STORIES.md#us-23-ac3) | [TC-49](04_ACCEPTANCE_TESTS.md#tc-49) |
| F-07 | [UC-21](05_FUNCTIONS_AND_USE_CASES.md#uc-21) | [US-23](02_USER_STORIES.md#us-23) | [US-23.AC4](02_USER_STORIES.md#us-23-ac4) | [TC-49](04_ACCEPTANCE_TESTS.md#tc-49) |
| F-07 | [UC-21](05_FUNCTIONS_AND_USE_CASES.md#uc-21) | [US-23](02_USER_STORIES.md#us-23) | [US-23.AC5](02_USER_STORIES.md#us-23-ac5) | [TC-49](04_ACCEPTANCE_TESTS.md#tc-49) |
| F-08 | [UC-22](05_FUNCTIONS_AND_USE_CASES.md#uc-22) | [US-24](02_USER_STORIES.md#us-24) | [US-24.AC1](02_USER_STORIES.md#us-24-ac1) | [TC-50](04_ACCEPTANCE_TESTS.md#tc-50) |
| F-08 | [UC-22](05_FUNCTIONS_AND_USE_CASES.md#uc-22) | [US-24](02_USER_STORIES.md#us-24) | [US-24.AC2](02_USER_STORIES.md#us-24-ac2) | [TC-50](04_ACCEPTANCE_TESTS.md#tc-50) |
| F-08 | [UC-22](05_FUNCTIONS_AND_USE_CASES.md#uc-22) | [US-24](02_USER_STORIES.md#us-24) | [US-24.AC3](02_USER_STORIES.md#us-24-ac3) | [TC-50](04_ACCEPTANCE_TESTS.md#tc-50) |
| F-08 | [UC-22](05_FUNCTIONS_AND_USE_CASES.md#uc-22) | [US-24](02_USER_STORIES.md#us-24) | [US-24.AC4](02_USER_STORIES.md#us-24-ac4) | [TC-50](04_ACCEPTANCE_TESTS.md#tc-50) |

---

<a id="reverse-test-case-lookup"></a>
## 2. Reverse Test Case Lookup (`TC-01..TC-55 → Function/UC → Story → ACs → Automated Evidence`)

| Test case | Function and use case | User stories | Exact ACs or enabler | Automated Suite & Execution Evidence (`main`) |
|---|---|---|---|---|
| [TC-01](04_ACCEPTANCE_TESTS.md#tc-01) | F-01 → UC-01 | US-01 | US-01.AC1, US-01.AC4 | `FUNC-55` (`test_ac_1_6_...`), `QA-02` — **Pass** |
| [TC-02](04_ACCEPTANCE_TESTS.md#tc-02) | F-01 → UC-01 | US-01 | US-01.AC2, US-01.AC3 | `FUNC-26` (`test_invalid_role_and_email_case`), `UI-01`, `QA-02` — **Pass** |
| [TC-03](04_ACCEPTANCE_TESTS.md#tc-03) | F-01 → UC-01 | US-01 | US-01.AC4 | `FUNC-55`, `QA-02` (role privilege escalation blocked) — **Pass** |
| [TC-04](04_ACCEPTANCE_TESTS.md#tc-04) | F-01 → UC-02 | US-02 | US-02.AC1, US-02.AC2, US-02.AC4 | `FUNC-11`, `FUNC-55`, `UI-02` — **Pass** |
| [TC-05](04_ACCEPTANCE_TESTS.md#tc-05) | F-01 → UC-02; F-01 → UC-03 | US-02, US-04 | US-02.AC3, US-02.AC4, US-04.AC2 | `FUNC-10` (`test_anonymous_and_forged_role`), `QA-05` (`DEF-03` fix) — **Pass** |
| [TC-06](04_ACCEPTANCE_TESTS.md#tc-06) | F-01 → UC-02 | US-03 | US-03.AC1, US-03.AC2, US-03.AC3 | `QA-01`, `QA-13` (CSRF enabled + logout session invalidation) — **Pass** |
| [TC-07](04_ACCEPTANCE_TESTS.md#tc-07) | F-01 → UC-03 | US-04 | US-04.AC1, US-04.AC2 | `FUNC-01..10`, `FUNC-41`, `QA-15` — **Pass** |
| [TC-08](04_ACCEPTANCE_TESTS.md#tc-08) | F-01 → UC-03 | US-04 | US-04.AC4 | `FUNC-53`, `FUNC-57` (`test_ac_1_8_admin_teacher_crud_and_rbac`) — **Pass** |
| [TC-09](04_ACCEPTANCE_TESTS.md#tc-09) | F-02 → UC-04 | US-05 | US-05.AC1 | `FUNC-20..22` (`test_inactive_and_subject_counts`) — **Pass** |
| [TC-10](04_ACCEPTANCE_TESTS.md#tc-10) | F-02 → UC-04 | US-05 | US-05.AC2, US-05.AC3, US-05.AC4 | `QA-03` (`DEF-01` fix: `positive_int` + `published` only) — **Pass** |
| [TC-11](04_ACCEPTANCE_TESTS.md#tc-11) | F-02 → UC-04; F-03 → UC-10 | US-05, US-12 | US-05.AC2, US-12.AC3 | `FUNC-56` (`test_ac_1_7_...`), `UI-03` — **Pass** |
| [TC-12](04_ACCEPTANCE_TESTS.md#tc-12) | F-02 → UC-04 | US-06 | US-06.AC1, US-06.AC2 | `FUNC-12`, `FUNC-23`, `FUNC-33`, `FUNC-56`, `UI-04` — **Pass** |
| [TC-13](04_ACCEPTANCE_TESTS.md#tc-13) | F-02 → UC-04 | US-05, US-06 | US-05.AC4, US-06.AC3, US-06.AC4 | `FUNC-13..19`, `FUNC-23`, `FUNC-27..32`, `UI-05`, `QA-04` (`DEF-02` fix) — **Pass** |
| [TC-14](04_ACCEPTANCE_TESTS.md#tc-14) | F-02 → UC-04; F-03 → UC-10 | US-06, US-12 | US-06.AC1, US-06.AC3, US-12.AC3 | `FUNC-51`, `FUNC-56`, `QA-04` (multi-lesson subquery `34225dd`) — **Pass** |
| [TC-15](04_ACCEPTANCE_TESTS.md#tc-15) | F-02 → UC-05; F-03 → UC-11 | US-07, US-25 | US-07.AC1, US-25.AC3 | `FUNC-35..37`, `UI-AUTO-03`, `UI-07` — **Pass** |
| [TC-16](04_ACCEPTANCE_TESTS.md#tc-16) | F-02 → UC-05 | US-07 | US-07.AC2 | `FUNC-34`, `FUNC-38..40` (`test_unavailable_content_never_signed`) — **Pass** |
| [TC-17](04_ACCEPTANCE_TESTS.md#tc-17) | F-02 → UC-05 | US-07 | US-07.AC3, US-07.AC5 | `INT-18`, `INT-24` (`test_signer_encodes_path_...`, `test_transport_...`) — **Pass** |
| [TC-18](04_ACCEPTANCE_TESTS.md#tc-18) | F-02 → UC-05 | US-07 | US-07.AC4 | `INT-19..23`, `INT-25..27` (`test_upstream_failure_does_not_leak_details`) — **Pass** |
| [TC-19](04_ACCEPTANCE_TESTS.md#tc-19) | F-02 → UC-05 | US-07 | US-07.AC5 | `FUNC-49`, `UI-AUTO-04` (`test_legacy_pdf_url_still_works`) — **Pass** |
| [TC-20](04_ACCEPTANCE_TESTS.md#tc-20) | F-02 → UC-06 | US-08 | US-08.AC1, US-08.AC2, US-08.AC4 | `FUNC-21..22`, `INT-36`, `UI-06` — **Pass** |
| [TC-21](04_ACCEPTANCE_TESTS.md#tc-21) | F-02 → UC-06 | US-08 | US-08.AC3, US-08.AC4 | `FUNC-22`, `QA-10` (public assessment detail excludes questions/answers) — **Pass** |
| [TC-22](04_ACCEPTANCE_TESTS.md#tc-22) | F-03 → UC-07 | US-09 | US-09.AC1, US-09.AC3, US-09.AC5 | `INT-13` (`test_admin_can_attach_and_replace_storage_source`) — **Pass** |
| [TC-23](04_ACCEPTANCE_TESTS.md#tc-23) | F-03 → UC-07 | US-09 | US-09.AC2 | `FUNC-42..48`, `INT-14..17` (`test_admin_rejects_invalid_source`) — **Pass** |
| [TC-24](04_ACCEPTANCE_TESTS.md#tc-24) | F-02 → UC-04; F-03 → UC-07 | US-06, US-09 | US-06.AC4, US-09.AC4 | `FUNC-38`, `FUNC-51`, `INT-31` (`test_ac_1_9_...`) — **Pass** |
| [TC-25](04_ACCEPTANCE_TESTS.md#tc-25) | F-03 → UC-08; F-03 → UC-11 | US-10, US-25 | US-10.AC1, US-25.AC1 | `FUNC-52`, `FUNC-57`, `UI-18` — **Pass** |
| [TC-26](04_ACCEPTANCE_TESTS.md#tc-26) | F-03 → UC-08 | US-10 | US-10.AC2 | `FUNC-24`, `FUNC-27..32` (`test_unique_correct_and_required_correct`) — **Pass** |
| [TC-27](04_ACCEPTANCE_TESTS.md#tc-27) | F-03 → UC-08 | US-10 | US-10.AC3, US-10.AC4 | `FUNC-01..03`, `FUNC-11..12`, `FUNC-57` — **Pass** |
| [TC-28](04_ACCEPTANCE_TESTS.md#tc-28) | F-03 → UC-09; F-03 → UC-11 | US-11, US-25 | US-11.AC1, US-11.AC2, US-11.AC4, US-25.AC2 | `FUNC-53`, `INT-31`, `UI-18` — **Pass** |
| [TC-29](04_ACCEPTANCE_TESTS.md#tc-29) | F-03 → UC-09 | US-11 | US-11.AC2, US-11.AC3 | `QA-06` (`DEF-04` fix: `_validate_assessment_questions_subject`) — **Pass** |
| [TC-30](04_ACCEPTANCE_TESTS.md#tc-30) | F-03 → UC-09; F-04 → UC-15 | US-11, US-16 | US-11.AC4, US-16.AC5 | `QA-07` (`DEF-05` / `D-02` / `OBS-01` — safe learner handling, shell allowed) — **Partial (`D-02`)** |
| [TC-31](04_ACCEPTANCE_TESTS.md#tc-31) | F-03 → UC-10; F-03 → UC-11 | US-12, US-25 | US-12.AC1, US-12.AC2, US-12.AC4, US-12.AC5, US-25.AC3 | `INT-30` (`test_ac_1_4_erd_models_and_relationships`), `FUNC-51` — **Pass** |
| [TC-32](04_ACCEPTANCE_TESTS.md#tc-32) | F-04 → UC-12; F-04 → UC-14; F-05 → UC-16 | US-13, US-15, US-18 | US-13.AC1, US-13.AC4, US-15.AC1, US-18.AC3 | `INT-29`, `INT-32` (`test_ac_2_3_...`), `UI-08` — **Pass** |
| [TC-33](04_ACCEPTANCE_TESTS.md#tc-33) | F-04 → UC-12; F-04 → UC-13 | US-13, US-14 | US-13.AC2, US-14.AC1, US-14.AC2 | `INT-29` (`test_exam_autosave_resume_submit_and_history`), `INT-32`, `UI-09..10` — **Pass** |
| [TC-34](04_ACCEPTANCE_TESTS.md#tc-34) | F-04 → UC-13 | US-14 | US-14.AC1, US-14.AC3 | `INT-34` (`test_ac_2_7_batch_resync_after_offline_...`), `UI-AUTO-02` — **Pass** |
| [TC-35](04_ACCEPTANCE_TESTS.md#tc-35) | F-01 → UC-03; F-04 → UC-12; F-04 → UC-13; F-05 → UC-16 | US-04, US-13, US-14, US-18 | US-04.AC3, US-13.AC3, US-14.AC4, US-18.AC4 | `FUNC-58` (`test_ac_2_5_...`), `INT-32`, `INT-37` — **Pass** |
| [TC-36](04_ACCEPTANCE_TESTS.md#tc-36) | F-04 → UC-14 | US-15 | US-15.AC1, US-15.AC2 | `INT-32`, `UI-10` — **Pass** |
| [TC-37](04_ACCEPTANCE_TESTS.md#tc-37) | F-04 → UC-14 | US-15 | US-15.AC3 | `FUNC-54` (`test_expired_attempt_auto_submits`), `INT-33` (`test_ac_2_4_...`) — **Pass** |
| [TC-38](04_ACCEPTANCE_TESTS.md#tc-38) | F-03 → UC-08; F-05 → UC-16 | US-10, US-18 | US-10.AC4, US-18.AC5 | `FUNC-52`, `QA-09` (`DEF-06` fix: historical `AttemptAnswer` review) — **Pass** |
| [TC-39](04_ACCEPTANCE_TESTS.md#tc-39) | F-04 → UC-13; F-04 → UC-14; F-04 → UC-15 | US-14, US-15, US-17 | US-14.AC4, US-15.AC3, US-15.AC4, US-17.AC3 | `INT-32`, `INT-33` (`409` locked after submit/timeout) — **Pass** |
| [TC-40](04_ACCEPTANCE_TESTS.md#tc-40) | F-04 → UC-15; F-05 → UC-16 | US-16, US-18 | US-16.AC1, US-16.AC3, US-16.AC4, US-16.AC5, US-18.AC1 | `FUNC-58`, `INT-29`, `INT-33`, `UI-11`, `UI-15` — **Pass** |
| [TC-41](04_ACCEPTANCE_TESTS.md#tc-41) | F-04 → UC-15 | US-16 | US-16.AC1, US-16.AC3, US-16.AC5 | `QA-08` (weighted grading `1+4 / 10 = 50.0%`) — **Pass** |
| [TC-42](04_ACCEPTANCE_TESTS.md#tc-42) | F-04 → UC-12; F-04 → UC-15 | US-13, US-16 | US-13.AC3, US-16.AC2 | `FUNC-25` (`test_selected_option_must_belong_to_question`), `INT-32` — **Pass** |
| [TC-43](04_ACCEPTANCE_TESTS.md#tc-43) | F-04 → UC-15 | US-16, US-17 | US-16.AC4, US-17.AC1, US-17.AC2, US-17.AC3 | `INT-33` (`test_ac_2_4_...` idempotent duplicate submit) — **Pass** |
| [TC-44](04_ACCEPTANCE_TESTS.md#tc-44) | F-05 → UC-16 | US-18 | US-18.AC1, US-18.AC2, US-18.AC3, US-18.AC4 | `FUNC-58` (`test_ac_2_5_...`), `UI-15` — **Pass** |
| [TC-45](04_ACCEPTANCE_TESTS.md#tc-45) | F-05 → UC-17 | US-19 | US-19.AC1, US-19.AC2, US-19.AC3, US-19.AC4 | `INT-29`, `INT-34` (`test_ac_2_7_...`), `UI-03` — **Pass** |
| [TC-46](04_ACCEPTANCE_TESTS.md#tc-46) | F-07 → UC-20 | US-20 | US-20.AC1, US-20.AC2, US-20.AC3, US-20.AC4 | `INT-36` (`test_assessment_classification_materials_...`), `UI-06`, `UI-08` — **Pass** |
| [TC-47](04_ACCEPTANCE_TESTS.md#tc-47) | F-06 → UC-18 | US-21 | US-21.AC1, US-21.AC2, US-21.AC3, US-21.AC4 | `INT-35`, `UI-12`, `QA-14` (`[1.0, 10.0]` proficiency & bounds) — **Pass** |
| [TC-48](04_ACCEPTANCE_TESTS.md#tc-48) | F-06 → UC-19 | US-22 | US-22.AC1, US-22.AC2, US-22.AC3, US-22.AC4 | `INT-35` (`test_adaptive_practice_...`), `UI-13..14`, `QA-13`, `E2E-03` — **Pass** |
| [TC-49](04_ACCEPTANCE_TESTS.md#tc-49) | F-07 → UC-21 | US-23 | US-23.AC1, US-23.AC2, US-23.AC3, US-23.AC4, US-23.AC5 | `INT-37` (`test_result_analysis_learning_rules_...`), `UI-16`, `UI-19`, `E2E-04` — **Pass** |
| [TC-50](04_ACCEPTANCE_TESTS.md#tc-50) | F-08 → UC-22 | US-24 | US-24.AC1, US-24.AC2, US-24.AC3, US-24.AC4 | `INT-38` (`test_admin_analytics_...`), `UI-20`, `QA-15`, `E2E-05` — **Pass** |
| [TC-51](04_ACCEPTANCE_TESTS.md#tc-51) | F-03 → UC-11 | US-25 | US-25.AC1, US-25.AC2, US-25.AC3, US-25.AC4 | `INT-01..06`, `INT-12`, `QA-11` (`DEF-07a` fix) — **Pass** |
| [TC-52](04_ACCEPTANCE_TESTS.md#tc-52) | Engineering enabler | — | EN-01 Schema and migration readiness | `INT-07`, `INT-14..17`, `INT-30`, `QA-12` (`DEF-07b` fix) — **Pass** |
| [TC-53](04_ACCEPTANCE_TESTS.md#tc-53) | Engineering enabler | — | EN-02 Reproducible setup and deployment | `INT-08..11`, `INT-28`, `.github/workflows/ci.yml`, `QA-12` — **Pass** |
| [TC-54](04_ACCEPTANCE_TESTS.md#tc-54) | F-03 → UC-07; EN-03 | US-09 | US-09.AC4; EN-03 Integration and UAT | `INT-31`, `E2E-01..E2E-05` ([TEST_SCENARIOS_AND_DATA.md](../testing/TEST_SCENARIOS_AND_DATA.md)) — **Pass** |
| [TC-55](04_ACCEPTANCE_TESTS.md#tc-55) | F-03 → UC-11 | US-25 | US-25.AC5 | Team manual content-source & copyright register — **Governance** |

---

## 3. Engineering Enabler Traceability

| Enabler | Cases | WBS | Verification Artifact |
|---|---|---|---|
| `EN-01` Schema and migrations (13 PostgreSQL 16 tables, 4 Alembic revisions) | [TC-52](04_ACCEPTANCE_TESTS.md#tc-52) | 1.4, 2.2 | `migrations/versions/`, [schema.sql](../schema.sql), `tests/test_deva.py` |
| `EN-02` Setup, CI pipeline, Render/Docker deployment and secret exclusion | [TC-53](04_ACCEPTANCE_TESTS.md#tc-53) | 1.5, 3.7 | [README.md](../../README.md), [Dockerfile](../../Dockerfile), [render.yaml](../../render.yaml), [.github/workflows/ci.yml](../../.github/workflows/ci.yml) |
| `EN-03` Integrated learner/staff flows, milestone regression and UAT | [TC-54](04_ACCEPTANCE_TESTS.md#tc-54) | 1.9, 2.7, 3.6 | [TEST_EXECUTION_REPORT.md](../testing/TEST_EXECUTION_REPORT.md), [REGRESSION_CHECKLIST.md](../testing/REGRESSION_CHECKLIST.md) |
