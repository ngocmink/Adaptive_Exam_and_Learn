# Acceptance test plan and cases

Hierarchy navigation: [Requirements index](README.md) · [Product Vision & Scope](01_BUSINESS_PROBLEM.md) · [Functions & Use Cases](05_FUNCTIONS_AND_USE_CASES.md) · [User Stories](02_USER_STORIES.md) · [Code Traceability](03_TRACEABILITY.md) · [AC-to-Test Matrix](06_AC_TEST_TRACEABILITY.md).

- **Specification structure**: 55 acceptance cases (`TC-01..TC-55`) covering all **25 User Stories (`105` explicit ACs)** and **3 Engineering Enablers (`EN-01..EN-03`)**.
- **Initial baseline**: `17–20 November 2026` (`3d04e11` / `4045816`).
- **Executed baseline on `main`**: `December 2026` (following QA defect fixes `6cc3e2a` and Sprint 3 completion `2d552da` / `458f98f`).
- **Execution summary**: **53 / 55 Pass** (`100%` of software features across Sprint 1–3), **1 Policy / By-Design (`TC-30` — `D-02` / `OBS-01`)**, **1 Manual Content Governance (`TC-55` — `US-25.AC5`)**, **0 Fail**. Full logs and screenshots are recorded in [TEST_EXECUTION_REPORT.md](../testing/TEST_EXECUTION_REPORT.md) and [EVIDENCE.md](../testing/EVIDENCE.md).

## Test environment

Record the actual commit, browser, application URL, database target, schema revision and storage bucket before execution. Do not assume a locally running Flask process uses a local database: `DATABASE_URL` can point to shared Render.

Run destructive, retry, expiry, content-edit and analytics fixtures against an isolated PostgreSQL database (`exam_test`), not the shared Render environment. Existing pytest fixtures reset only an explicitly configured `exam_test` distinct from the development database (`validate_test_database()` + `ALLOW_TEST_DB_RESET=yes` in `tests/conftest.py`). Do not copy production secrets into screenshots or evidence files.

For PDF integration use an approved private test bucket/file, or mocked/read-only access to an approved PDF. Record only bucket/path and material ID; redact signed URL tokens and API keys.

## Fixture catalogue

| Fixture | Required data |
|---|---|
| F-USER | Anonymous browser, student A, student B, teacher and administrator, each with a known test-only password |
| F-SUBJECT | Active subjects S1/S2 and an inactive subject; two published S1 lessons L1/L2, one S2 lesson, a draft and an archived lesson |
| F-PDF | Active S1 material M1 with a private bucket/path; another distinct PDF M2; supported legacy URL material; inactive material; nonexistent storage path |
| F-LINK | M1 linked to L1 and L2; M2 linked only to L2; one unlinked material; a cross-subject link attempt |
| F-QUESTION | Four reviewed active S1 questions Q1–Q4, four nonempty options each and exactly one correct option, with topic and explanation; an S2 question and a disabled question |
| F-QUIZ | A fixed S1 assessment with Q1–Q4, points 1 each, pass_score 50 and sufficient duration; an inactive assessment |
| F-WEIGHT | Separate assessment with points Q1=1, Q2=2, Q3=3, Q4=4. Correct Q1/Q4 only earns 5/10 = 50% |
| F-TIME | A short-duration test and controllable server clock/worker for expiry tests. Browser-clock changes alone do not simulate a server deadline |
| F-ANALYTICS | Controlled attempts across completed, in-progress and unanswered items (`started_attempts`, `completed_attempts`, `completion_rate`, `average_score`, 5-band distribution, question-bank usage and error rates) |
| F-ADAPT | Approved `[1.0, 10.0]` proficiency transitions (`5.0` initial baseline, `+Δ`/`-Δ` clamped updates) and question-pool examples including boundaries and exhaustion (`pool_exhausted`) |
| F-RULE | `LearningRule` rows (`topic:<name> < threshold` / overall thresholds) plus active matching material/practice, inactive targets, 100%-score `no_review_needed` and `no_matching_content` cases |

## Running a case

1. Confirm its fixture and decisions are ready; otherwise mark Blocked with the reason.
2. Execute the listed action and record actual HTTP/UI/database behavior.
3. Compare every relevant acceptance criterion, not only the happy path.
4. Record Pass, Fail or Blocked, evidence, defect ID and tested commit.
5. Retest after a fix; previous evidence remains tied to its original commit.

For authenticated write requests, verify real CSRF token enforcement (`GET /api/csrf` + `X-CSRF-Token`) in addition to functional test-client suites.

## Requirement lookup

Each case below lists exact AC references and current verification status on `main`. Look up its function, use case and story in [the reverse index](06_AC_TEST_TRACEABILITY.md#reverse-test-case-lookup).

## Accounts and permissions (`F-01`)

| Case | Story | Action and fixture | Expected result | AC references | Status (`main`) |
|---|---|---|---|---|---:|
| <a id="tc-01"></a>TC-01 | US-01 | Register a valid new F-USER student; inspect the created record and response. | One student account, hashed password, no hash/secret returned, clear success. | US-01.AC1, US-01.AC4 | **Pass** |
| <a id="tc-02"></a>TC-02 | US-01 | Register duplicate email with changed case/spaces; try malformed email, empty name and too-short password. | Controlled 4xx responses (`409`/`400`); no duplicate or partial account. | US-01.AC2, US-01.AC3 | **Pass** |
| <a id="tc-03"></a>TC-03 | US-01 | Include `role=admin` or `role=teacher` in registration. | Resulting account remains `student`; no privilege escalation. | US-01.AC4 | **Pass** |
| <a id="tc-04"></a>TC-04 | US-02 | Log in each role; refresh and call `/api/auth/me`. | Correct identity persists; student redirects to `/account`, staff to `/admin`. | US-02.AC1, US-02.AC2, US-02.AC4 | **Pass** |
| <a id="tc-05"></a>TC-05 | US-02 | Use wrong password/nonexistent email; tamper session role and invalid/boolean user ID. | No authenticated access (`401`/`403`); forged client role does not override database role (`DEF-03` fixed in `6cc3e2a`). | US-02.AC3, US-02.AC4, US-04.AC2 | **Pass** |
| <a id="tc-06"></a>TC-06 | US-03 | Login → logout → private request → login again, with real CSRF enabled; also omit/alter the token on a write. | Logout clears access, re-login works, missing/invalid CSRF is rejected (`400`). | US-03.AC1, US-03.AC2, US-03.AC3 | **Pass** |
| <a id="tc-07"></a>TC-07 | US-04 | Anonymous and student callers invoke each staff create/edit/disable/read endpoint. | Anonymous API access denied (`401`); student gets `403` for staff actions. No data changed. | US-04.AC1, US-04.AC2 | **Pass** |
| <a id="tc-08"></a>TC-08 | US-04 | Teacher/admin perform authorized sample content operations; student tries the same direct URLs; teacher tries user-role change. | Staff succeeds on content CRUD; only `admin` can change user roles; student denied at server. | US-04.AC4 | **Pass** |

## Catalogue and PDFs (`F-02`)

| Case | Story | Action and fixture | Expected result | AC references | Status (`main`) |
|---|---|---|---|---|---:|
| <a id="tc-09"></a>TC-09 | US-05 | List subjects with active/inactive F-SUBJECT data and known material/test counts. | Active subjects only; counts reconcile without join multiplication. | US-05.AC1 | **Pass** |
| <a id="tc-10"></a>TC-10 | US-05 | List lessons by S1; test invalid `subject_id=x`, another subject, draft and archived rows. | Correct ordered scope; invalid filter rejected (`400`); only `published` lessons returned (`DEF-01` fixed in `6cc3e2a`). | US-05.AC2, US-05.AC3, US-05.AC4 | **Pass** |
| <a id="tc-11"></a>TC-11 | US-05, US-12 | Use learner subject/lesson controls and compare selection with `/api/lessons` and actual links. | Label, selected IDs and retrieved content agree; no subject ID accidentally used as a lesson ID. | US-05.AC2, US-12.AC3 | **Pass** |
| <a id="tc-12"></a>TC-12 | US-06 | Combine material search, S1, L2 and supported difficulty; try accented and unaccented search. | Only matching active records; `unaccent` behavior and metadata consistent. | US-06.AC1, US-06.AC2 | **Pass** |
| <a id="tc-13"></a>TC-13 | US-06 | Use a result set larger than one page; request page 0, negative/oversized limits, invalid difficulty, literal `%`/`_` search and no matches. | Valid stable pages/totals; invalid inputs rejected (`400`); `%`/`_` escaped literally (`DEF-02` fixed in `6cc3e2a`); clear empty state. | US-05.AC4, US-06.AC3, US-06.AC4 | **Pass** |
| <a id="tc-14"></a>TC-14 | US-06, US-12 | With F-LINK, call `/api/materials?lesson_id=L2` and traverse pages; compare all-material listing. | HTTP `200`; M1/M2 each appear once; subquery avoids duplicate-alias SQL issues (`34225dd`). | US-06.AC1, US-06.AC3, US-12.AC3 | **Pass** |
| <a id="tc-15"></a>TC-15 | US-07 | Open M1 then M2 as student; compare distinctive PDF content to bucket/path. | Correct different files, visible reader (`/reading`), authorized endpoint used. | US-07.AC1, US-25.AC3 | **Pass** |
| <a id="tc-16"></a>TC-16 | US-07 | Call `/api/materials/M1/file` anonymously, with nonexistent material, inactive material and inactive parent subject. | `401` for anonymous; `404` for unavailable content; no signing before permission checks. | US-07.AC2 | **Pass** |
| <a id="tc-17"></a>TC-17 | US-07 | Open private PDF; inspect response headers/page source; reopen with a fresh authenticated request. | Temporary same-storage-origin URL, 1-hour (`3600s`) bounded expiry, `private, no-store` redirect, no secret in page. | US-07.AC3, US-07.AC5 | **Pass** |
| <a id="tc-18"></a>TC-18 | US-07 | Simulate missing key/config, missing object, timeout, malformed response and unexpected redirect origin. | Controlled `503`/`404`/`502` as applicable; no credential or upstream-body leakage. | US-07.AC4 | **Pass** |
| <a id="tc-19"></a>TC-19 | US-07 | Open supported `pdf/...`, `/static/pdf/...` and external PDF URL records; attempt `../` traversal. | Supported legacy documents still open; path traversal is rejected (`404`/`400`). | US-07.AC5 | **Pass** |
| <a id="tc-20"></a>TC-20 | US-08 | Search assessments and combine subject, linked lesson and type filters; inspect displayed counts/duration. | Correct active assessments and accurate metadata; stable pagination. | US-08.AC1, US-08.AC2, US-08.AC4 | **Pass** |
| <a id="tc-21"></a>TC-21 | US-08 | Request public assessment list/detail as anonymous; inspect JSON; request inactive/nonexistent ID. | No answer key/explanations leaked in public summaries; unavailable detail rejected (`404`). | US-08.AC3, US-08.AC4 | **Pass** |

## Staff content and mapping (`F-03`)

| Case | Story | Action and fixture | Expected result | AC references | Status (`main`) |
|---|---|---|---|---|---:|
| <a id="tc-22"></a>TC-22 | US-09 | Staff registers a PDF by path, then edits only its title; replace storage source with supported URL and vice versa. | One correct record; metadata edit retains source; replacement clears obsolete source fields cleanly. | US-09.AC1, US-09.AC3, US-09.AC5 | **Pass** |
| <a id="tc-23"></a>TC-23 | US-09 | Send incomplete bucket/path, both URL and path, wrong bucket, absolute path, traversal, control characters and non-PDF path. | Controlled `400` rejection and DB `CheckConstraint` enforcement; no partial record. | US-09.AC2 | **Pass** |
| <a id="tc-24"></a>TC-24 | US-09 | Disable M1, refresh catalogue, request its file directly, then inspect prior references. | Hidden from learner catalogue and file access denied (`404`); record retained safely. | US-06.AC4, US-09.AC4 | **Pass** |
| <a id="tc-25"></a>TC-25 | US-10 | Staff creates/updates a reviewed four-option question with subject/topic/explanation/difficulty. | Correct values and one correct option persisted; in-place option edits preserve `AttemptAnswer` FKs. | US-10.AC1, US-25.AC1 | **Pass** |
| <a id="tc-26"></a>TC-26 | US-10 | Try 3/5/empty options, zero/two correct options, difficulty 0/11/NaN/Infinity. | Rejected atomically (`400`); no unusable question or partial options persisted. | US-10.AC2 | **Pass** |
| <a id="tc-27"></a>TC-27 | US-10 | Filter staff questions by subject/topic/difficulty with paging; student requests detail; disable a question and start a new assessment. | Correct matching records for staff; student denied (`403`); disabled question excluded from new attempts. | US-10.AC3, US-10.AC4 | **Pass** |
| <a id="tc-28"></a>TC-28 | US-11 | Create/update an assessment with ordered valid questions, duration, threshold and type; toggle activation. | Correct membership/order/settings; disabled assessment hidden from learners and cannot be started. | US-11.AC1, US-11.AC2, US-11.AC4, US-25.AC2 | **Pass** |
| <a id="tc-29"></a>TC-29 | US-11 | Add an S2 question to an S1 assessment; submit duplicate/nonexistent question IDs; change assessment subject across existing questions. | Same-subject and reference rules strictly enforced (`400`, `DEF-04` fixed in `6cc3e2a`); atomic rollback. | US-11.AC2, US-11.AC3 | **Pass** |
| <a id="tc-30"></a>TC-30 | US-11 | Attempt to create a zero-question assessment shell (`question_ids: []`). | Learner side prevents empty quiz divide-by-zero safely; staff shell creation (`201`) tracked as Policy Decision `D-02` / `DEF-05` (`OBS-01`). | US-11.AC4, US-16.AC5 | **Partial (`D-02`)** |
| <a id="tc-31"></a>TC-31 | US-12, US-25 | Link M1 to L1/L2, repeat the pair and attempt cross-subject links; inspect imported mapping. | Multi-lesson reuse works; duplicate/cross-subject links rejected by composite FKs (`LessonMaterial`, `QuestionLesson`). | US-12.AC1, US-12.AC2, US-12.AC4, US-12.AC5, US-25.AC3 | **Pass** |

## Attempt lifecycle and grading (`F-04`, `F-05`)

| Case | Story | Action and fixture | Expected result | AC references | Status (`main`) |
|---|---|---|---|---|---:|
| <a id="tc-32"></a>TC-32 | US-13 | Student A opens F-QUIZ and starts work; inspect attempt before submitting. | Owned `in_progress` attempt, stable ID, `started_at` and server deadline exist immediately. | US-13.AC1, US-13.AC4, US-15.AC1, US-18.AC3 | **Pass** |
| <a id="tc-33"></a>TC-33 | US-13, US-14 | Answer two questions, wait for autosave acknowledgement, reload and resume. | Same owned attempt, answers/order preserved and remaining countdown not reset. | US-13.AC2, US-14.AC1, US-14.AC2 | **Pass** |
| <a id="tc-34"></a>TC-34 | US-14 | Disconnect network before an answer save, change answers offline, reconnect and batch resync. | Offline state banner displayed; queued `localStorage` answers resync cleanly via `POST /api/attempts/<id>/answers`. | US-14.AC1, US-14.AC3 | **Pass** |
| <a id="tc-35"></a>TC-35 | US-04, US-18 | Student B requests A's attempt save/submit/result/recommendation IDs; anonymous repeats. | Non-owner receives `404`; anonymous receives `401`/`302`; zero private leakage. | US-04.AC3, US-13.AC3, US-14.AC4, US-18.AC4 | **Pass** |
| <a id="tc-36"></a>TC-36 | US-15 | Start F-TIME, reload, alter client timer and recheck server remaining seconds. | Authoritative deadline enforced on server from `started_at + duration_minutes`. | US-15.AC1, US-15.AC2 | **Pass** |
| <a id="tc-37"></a>TC-37 | US-15 | Save some answers, close browser tabs, wait past deadline, then query history/results/overview. | Server finalizes and grades saved work automatically (`finalize_all_expired_attempts`); no extended time. | US-15.AC3 | **Pass** |
| <a id="tc-38"></a>TC-38 | US-10, US-18 | Complete an attempt, then soft-delete/remove a question in `/admin` and reopen `/quiz/results`. | Historical review reconstructs all 4 answered cards from `AttemptAnswer` with `is_retired` flag (`DEF-06` fixed in `6cc3e2a`). | US-10.AC4, US-18.AC5 | **Pass** |
| <a id="tc-39"></a>TC-39 | US-14, US-15, US-17 | Send answer saves after expiry or after manual completion. | Post-completion writes rejected (`409`) or auto-finalized at deadline without accepting late edits; final score unchanged. | US-14.AC4, US-15.AC3, US-15.AC4, US-17.AC3 | **Pass** |
| <a id="tc-40"></a>TC-40 | US-16 | On F-QUIZ, submit 2 correct, 1 wrong, 1 omitted; include forged client score fields. | `50.0%`, `correct=2`, `wrong=1`, `unanswered=1`; client score ignored; `pass_score=50` passes. | US-16.AC1, US-16.AC3, US-16.AC4, US-16.AC5, US-18.AC1 | **Pass** |
| <a id="tc-41"></a>TC-41 | US-16 | On F-WEIGHT (`1, 2, 3, 4` points), answer Q1 & Q4 correctly (`5/10`). | Weighted score `50.0%`, `is_passed=True`, accurate 1-decimal rounding (`QA-08`). | US-16.AC1, US-16.AC3, US-16.AC5 | **Pass** |
| <a id="tc-42"></a>TC-42 | US-16 | Submit another question's `option_id` or unserved question ID. | Foreign `option_id` rejected (`400` / DB composite FK guard); caller cannot spoof user identity. | US-13.AC3, US-16.AC2 | **Pass** |
| <a id="tc-43"></a>TC-43 | US-17 | Send repeated finalization requests for the same attempt ID. | Idempotent response returns the single finalized attempt/score without creating duplicate attempt rows. | US-16.AC4, US-17.AC1, US-17.AC2, US-17.AC3 | **Pass** |
| <a id="tc-44"></a>TC-44 | US-18 | Review own completed vs in-progress attempt URLs. | Completed attempt shows full breakdown & explanations; in-progress redirects `302` back to `/quiz`; zero divide-by-zero errors. | US-18.AC1, US-18.AC2, US-18.AC3, US-18.AC4 | **Pass** |
| <a id="tc-45"></a>TC-45 | US-19 | Student A has multiple attempts, Student B has one; open `/history` and `/api/attempts`. | Only own attempts returned in stable order with accurate KPI summary, resume/review actions and empty state. | US-19.AC1, US-19.AC2, US-19.AC3, US-19.AC4 | **Pass** |

## Adaptive learning, recommendations and analytics (`F-06`, `F-07`, `F-08` — Sprint 3)

| Case | Story | Action and fixture | Expected result | AC references | Status (`main`) |
|---|---|---|---|---|---:|
| <a id="tc-46"></a>TC-46 | US-20 | Staff attaches `topic`, `lesson_ids` and supporting `material_ids` to an assessment; student views `/api/assessments/<id>/resources`; staff disables a linked PDF. | Active supporting PDFs and related topics visible to signed-in learners (`401` anonymous); disabled PDF/archived lesson hidden immediately. | US-20.AC1, US-20.AC2, US-20.AC3, US-20.AC4 | **Pass** |
| <a id="tc-47"></a>TC-47 | US-21 | Query `/api/practice/profile` with no history, after mixed answers, and at `[1.0, 10.0]` boundaries. | Initial `5.0/10` (`Trung bình`), accurate subject/lesson/topic proficiency updates clamped strictly within `[1.0, 10.0]` (`QA-14`), private per student. | US-21.AC1, US-21.AC2, US-21.AC3, US-21.AC4 | **Pass** |
| <a id="tc-48"></a>TC-48 | US-22 | Run adaptive practice (`/practice`): answer right then wrong, verify served question IDs, exhaust topic pool, finish early, and retest fixed `/quiz`. | Difficulty increases on correct, decreases on wrong, **no question repeated**, clean `pool_exhausted` completion, `__ADAPTIVE_ENGINE__` hidden from fixed assessments, zero fixed-quiz regression. | US-22.AC1, US-22.AC2, US-22.AC3, US-22.AC4 | **Pass** |
| <a id="tc-49"></a>TC-49 | US-23 | Configure `LearningRule`; evaluate weak-topic attempt, 100%-correct attempt, and subject with no active materials; request as another student. | Deduplicated material/practice/adaptive suggestions with explicit `reason` (`recommendations_ready`); distinct `no_review_needed` and `no_matching_content` states; non-owner blocked (`404`). | US-23.AC1, US-23.AC2, US-23.AC3, US-23.AC4, US-23.AC5 | **Pass** |
| <a id="tc-50"></a>TC-50 | US-24 | With controlled completed & in-progress attempts, inspect `/admin/analytics` and `/api/admin/analytics`; test anonymous and student callers. | Exact reconciliation of `started_attempts`, `completed_attempts`, `completion_rate`, `average_score`, 5-band distribution, question-bank usage, and `hardest_questions`/`hardest_topics`; `401`/`403` enforced. | US-24.AC1, US-24.AC2, US-24.AC3, US-24.AC4 | **Pass** |

## Data, deployment, regression and governance (`EN-01..EN-03`, `US-25`)

| Case | Story or enabler | Action and fixture | Expected result | AC references | Status (`main`) |
|---|---|---|---|---|---:|
| <a id="tc-51"></a>TC-51 | US-25 | Import reviewed workbooks twice (including explicit IDs, invalid rows and flipped correct option). | Idempotent import, sequence alignment, atomic rollback on invalid difficulty, option-flip succeeds (`DEF-07` fixed in `6cc3e2a`). | US-25.AC1, US-25.AC2, US-25.AC3, US-25.AC4 | **Pass** |
| <a id="tc-52"></a>TC-52 | WBS 1.4, 2.2 | On isolated PostgreSQL `exam_test`, run `upgrade head`, `downgrade 20261115_01`, and `upgrade head`. | Clean 13-table schema, constraints enforced, reversible migration naming (`DEF-07` fixed in `6cc3e2a`, verified in `QA-12`). | EN-01 Schema/migrations | **Pass** |
| <a id="tc-53"></a>TC-53 | WBS 1.5, 3.7 | Follow `README.md` / `docker-compose.yml` / `.github/workflows/ci.yml` / `render.yaml`; inspect `.gitignore` and `/health`. | Reproducible setup, `.env` and `*.xlsx` private data excluded from Git, `/health` returns `200`, CI workflow runs syntax + 100 pytest cases. | EN-02 Setup/deployment | **Pass** |
| <a id="tc-54"></a>TC-54 | WBS 1.9, 2.7, 3.6 | End-to-end journey across Admin authoring → Student PDF reading → Timed exam → Adaptive practice → `LearningRule` review → Admin analytics. | Full cross-module journey passes (`E2E-01..E2E-05` in [TEST_SCENARIOS_AND_DATA.md](../testing/TEST_SCENARIOS_AND_DATA.md)) with zero critical/high defects. | US-09.AC4; EN-03 | **Pass** |
| <a id="tc-55"></a>TC-55 | US-25 | Inspect team content-source register and authorship/usage-rights notes for imported study materials. | Organizational content-governance check prior to external public distribution (manual team review record). | US-25.AC5 | **Governance (Manual)** |

## Defect and evidence template

```text
Case ID:
Story and AC IDs:
Commit / environment / schema revision:
Executed by / date:
Fixture IDs and relevant setup:
Exact steps / request (redacted):
Expected result:
Actual result:
Status: Pass | Partial | Governance | Fail
Evidence path / screenshot / safe response excerpt:
Defect ID and severity:
Retest commit and outcome:
```

## Release checklist (End of Sprint 3)

- [x] Every user story (`US-01..US-25`) has explicit AC IDs (`105` ACs) and linked test case IDs (`TC-01..TC-55`).
- [x] Product/technical decisions `D-01`, `D-03`, `D-04`, `D-05`, `D-06` are implemented and verified in code; `D-02` (0-question draft shell `TC-30`) is documented transparently as `OBS-01`.
- [x] Core account, library, PDF storage, staff CRUD and fixed-assessment paths pass `100%` on isolated PostgreSQL 16 (`exam_test`).
- [x] Autosave, offline batch resync, server-side deadline auto-submit, idempotency and cross-student privacy (`404`) have passing automated test evidence.
- [x] Sprint 3 adaptive practice, assessment supporting resources, `LearningRule` recommendations and `/admin/analytics` are fully implemented and verified (`tests/test_sprint3_features.py` 4/4 Pass).
- [x] Setup, 4 Alembic migrations, CI workflow, bug report (`DEF-01..DEF-07`) and milestone regression checklist are documented in `docs/testing/`.
- [ ] Final live demo URL / demo credentials (`Row 39`), presentation slides (`Row 50`), demo video (`Row 51`) and manual content-source register (`TC-55`) to be finalized for Week 16 defense.
