# Điều hướng Yêu cầu & Truy vết — VISE (Adaptive Exam and Learn)

Sử dụng cấu trúc truy vết hai chiều: **Function → Use Case → User Story (PBI) → Acceptance Criterion → Test Case → Mã nguồn & Bằng chứng thực thi**.

| Tệp | Mục đích | Đối chiếu Checklist |
|---|---|---|
| [01_BUSINESS_PROBLEM.md](01_BUSINESS_PROBLEM.md) | Tầm nhìn sản phẩm (Product Vision), giá trị cốt lõi, tác nhân chính, phạm vi, quy tắc nghiệp vụ (`BR-01..BR-14`) và các quyết định sản phẩm (`D-01..D-07`) | Dòng 2 — Product Vision |
| [05_FUNCTIONS_AND_USE_CASES.md](05_FUNCTIONS_AND_USE_CASES.md) | Danh mục **8 nhóm chức năng (`F-01..F-08`)** và **22 Use Cases (`UC-01..UC-22`)** của tác nhân/hệ thống | Dòng 5 — User Stories & Use Cases |
| [02_USER_STORIES.md](02_USER_STORIES.md) | **25 User Stories (`US-01..US-25`)** khớp 1–1 với [Product Backlog](../PRODUCT_BACKLOG.md) (`PBI-01..PBI-25`, 119 SP) và **105 mã AC tường minh (`US-xx.ACn`)** | Dòng 5 & Dòng 40–43 |
| [06_AC_TEST_TRACEABILITY.md](06_AC_TEST_TRACEABILITY.md) | Ma trận truy vết xuôi (`Function → UC → US → AC → TC`) và ngược (`TC → AC → US → UC → Function`) trên toàn bộ 105 AC và 55 ca kiểm thử nghiệm thu | Dòng 34 — Ma trận truy vết |
| [04_ACCEPTANCE_TESTS.md](04_ACCEPTANCE_TESTS.md) | **55 đặc tả ca kiểm thử nghiệm thu (`TC-01..TC-55`)** kèm dữ liệu mẫu (`F-USER..F-RULE`), thao tác, kết quả mong đợi, liên kết AC và trạng thái xác minh Sprint 1–3 | Dòng 16–21 & Dòng 34 |
| [03_TRACEABILITY.md](03_TRACEABILITY.md) | Truy vết cuối Sprint 3 từ WBS & User Story đến mã nguồn, bộ Pytest tự động (`100/100 Pass`) và lịch sử khắc phục lỗi | Dòng 24 & Dòng 34 |

### Tham chiếu chéo đến Báo cáo Kiểm thử & Thực thi (`docs/testing/`)

- [TEST_PLAN.md](../testing/TEST_PLAN.md) — Chiến lược kiểm thử tổng thể, ma trận phân quyền RBAC và môi trường PostgreSQL 16 cô lập (`exam_test`)
- [TEST_CASES.md](../testing/TEST_CASES.md) — 120 ca kiểm thử (`58` Chức năng + `24` Giao diện UI + `38` Tích hợp)
- [TEST_SCENARIOS_AND_DATA.md](../testing/TEST_SCENARIOS_AND_DATA.md) — 5 kịch bản End-to-End (`E2E-01..E2E-05`) & 3 bộ dữ liệu kiểm thử cô lập (`TD-01..TD-03`)
- [TEST_EXECUTION_REPORT.md](../testing/TEST_EXECUTION_REPORT.md) — Kết quả thực thi thực tế (`100/100` Pytest + `20/20` UI + `5/5` E2E)
- [BUG_REPORT.md](../testing/BUG_REPORT.md) — Phân tích nguyên nhân gốc & xác minh khắc phục cho `DEF-01..DEF-07`, `3d04e11` và `34225dd`
- [EVIDENCE.md](../testing/EVIDENCE.md) & [REGRESSION_CHECKLIST.md](../testing/REGRESSION_CHECKLIST.md) — Log thực thi, ảnh chụp màn hình UI và danh mục kiểm thử hồi quy theo mốc

Ví dụ truy vết: **F-02 → [UC-05](05_FUNCTIONS_AND_USE_CASES.md#uc-05) → [US-07](02_USER_STORIES.md#us-07) (`PBI-07`) → [US-07.AC2](02_USER_STORIES.md#us-07-ac2) → [TC-16](04_ACCEPTANCE_TESTS.md#tc-16) → `tests/test_material_storage.py::test_unavailable_content_never_signed` (`PASSED`)**.

*Lịch sử*: Hệ thống phân cấp được thiết lập ngày 20/11/2026 (`4045816` trên nhánh `feature/requirements-traceability` từ mốc `3d04e11`); hợp nhất vào `main` và cập nhật tháng 12/2026 để phản ánh các bản vá QA Sprint 1–2 (`34225dd`, `6cc3e2a`) và toàn bộ kết quả Sprint 3 (`2d552da`).
