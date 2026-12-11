# Báo cáo Kiểm thử Tổng hợp — Adaptive Exam and Learn (VISE)

> **Ánh xạ Checklist:** Dòng **22 — 9. Báo cáo kiểm thử** (Tổng hợp toàn bộ Sprint 1, Sprint 2 & Sprint 3)  
> **Dự án:** Adaptive Exam and Learn (VISE) — **Nhóm 18** (`172880` / `IT3180`)  
> **Repository:** `https://github.com/ngocmink/Adaptive_Exam_and_Learn`  
> **Commit kiểm chứng:** `2d552da` (`2d552dae14759f9365f03d4ced81d562eeb02daf`, ngày 06/12/2026 — Hoàn thiện Sprint 3)  
> **Ngày lập báo cáo:** 06/12/2026  
> **Bản Word đọc & kiểm tra:** [`docs/Bao_Cao_Kiem_Thu_Nhom18_Sprint3.docx`](../../docs/Bao_Cao_Kiem_Thu_Nhom18_Sprint3.docx) *(cập nhật từ `Bao_Cao_Kiem_Thu_Nhom18.docx`)*

---

## 1. Tóm tắt Điều hành (Executive Summary)

Sau khi hoàn thiện toàn bộ các hạng mục **Sprint 3** tại commit `2d552da` (Luyện tập thích ứng theo trình độ `app/common/adaptive.py` + `/practice`, Phân loại đề thi & Tài liệu bổ trợ `/api/assessments/<id>/resources`, Phân tích kết quả & Gợi ý ôn tập theo `LearningRule`, và Trang Thống kê nâng cao `/admin/analytics` — mở rộng hệ thống lên **69 route/API** trên **13 bảng chuẩn ERD**), đợt kiểm thử tổng thể trên **CSDL PostgreSQL 16 cô lập (`exam_test`)** đạt kết quả như sau:

| Hạng mục kiểm thử | Tổng số | Đạt (Pass) | Một phần (Partial) | Thủ công / Governance | Thất bại (Fail) | Tỷ lệ đạt |
|---|---:|---:|---:|---:|---:|---:|
| **Kiểm thử tự động Pytest (5 file `tests/test_*.py`)** | **100** | **100** | 0 | 0 | **0** | **100%** (61.50s) |
| **Kiểm chứng QA trực tiếp (CSRF S1–S3, biên thích ứng, `6cc3e2a`, migration)** | **14** | **14** | 0 | 0 | **0** | **100%** (+ 1 `OBS-01`) |
| **Kiểm tra cú pháp Python & JS (`py_compile` + `node --check`)** | **19** | **19** | 0 | 0 | **0** | **100%** |
| **Ca UI & Route thủ công (`UI-01..UI-28`)** | **28** | **28** | 0 | 0 | **0** | **100%** (kèm 8 ảnh UI) |
| **Kịch bản End-to-End (`E2E-01..E2E-06`)** | **6** | **6** | 0 | 0 | **0** | **100%** |
| **Ca nghiệm thu chuẩn (`TC-01..TC-55`)** | **55** | **53** | **1** | **1** | **0** | **96.4% tổng / 100% tính năng S1–S3** |

![Dashboard tổng hợp kết quả kiểm thử Sprint 1-3](evidence/pytest-summary-report.png)

### Kết luận nghiệm thu tại commit `2d552da`
- **Sprint 1 (Foundation), Sprint 2 (Core Flow người học) & Sprint 3 (Học thích ứng, Gợi ý ôn tập & Thống kê quản trị):** **HOÀN THÀNH & ĐẠT YÊU CẦU NGHIỆM THU**. Toàn bộ **100/100 ca Pytest** (bao gồm 4 bộ kiểm thử toàn diện của Sprint 3 trong `tests/test_sprint3_features.py`) và **53/53 ca nghiệm thu tính năng phần mềm** đều đạt **PASS**, không có thoái lui trên chế độ thi cố định (`/quiz`) hay bất kỳ lỗi `Critical`/`High` nào còn mở.
- **2 điểm mở phi chức năng / chính sách (ghi nhận minh bạch):**
  - **1 ca `Partial` (`TC-30`):** Chính sách đề thi 0 câu hỏi (`D-02`, ghi nhận `OBS-01`) — hệ thống xử lý an toàn không chia 0 nhưng vẫn cho phép lưu đề rỗng `201` nếu quản trị viên cố tình tạo.
  - **1 ca Governance thủ công (`TC-55`):** Hồ sơ rà soát nguồn & bản quyền học liệu nhập từ Excel (`US-25.AC5`) là bước duyệt nội dung thủ công của nhóm trước khi phát hành chính thức.

---

## 2. Chỉ mục Bộ tài liệu Kiểm thử & Báo cáo

### Mục 8 — Test (`tests/` & `tests/cases/`)
| Dòng Checklist | Hạng mục | Tài liệu | Tóm tắt nội dung (đồng bộ Sprint 3 `2d552da`) |
|---:|---|---|---|
| **16** | Test plan | [`tests/README.md`](../README.md) | Kế hoạch kiểm thử Sprint 1–3, cơ chế bảo vệ DB `exam_test`, ma trận RBAC 3 vai trò, danh mục **69 route/endpoint**. |
| **17** | Functional test case | [`tests/cases/functional-test-cases.md`](../cases/functional-test-cases.md) | **59 ca Pytest** chức năng & RBAC (29 hàm, 100% Pass) + **45 ca đặc tả nghiệp vụ** `TC-01..TC-50` (**44 Pass**, 1 Partial `TC-30`). |
| **18** | UI test case | [`tests/cases/ui-test-cases.md`](../cases/ui-test-cases.md) | **4 ca Pytest** HTML/UX-state + **7 JS syntax check** + **28 ca UI/Route** (`UI-01..UI-28`) trên 13 template & 7 file JS (kèm 8 ảnh UI thực tế). |
| **19** | Integration test case | [`tests/cases/integration-test-cases.md`](../cases/integration-test-cases.md) | **37 ca Pytest** tích hợp (27 hàm: PostgreSQL 16, Supabase Storage, Importer, LearningRule Engine, Analytics Aggregation — 100% Pass) + **15 hạng mục** `INT-01..INT-15`. |
| **20** | Test scenario | [`tests/cases/test-scenarios.md`](../cases/test-scenarios.md) | **6 kịch bản End-to-End** liên phân hệ (`E2E-01..E2E-06`, gồm `E2E-06` vòng lặp thích ứng Sprint 3: Thi → Gợi ý `LearningRule` → Luyện thích ứng → Thống kê `/admin/analytics`) — 6/6 Pass. |
| **21** | Test data | [`tests/cases/test-data.md`](../cases/test-data.md) | **4 nguồn dữ liệu mẫu** cô lập (0 PII thật) + **11/11 fixture chuẩn** (`F-USER`..`F-RULE`, bao gồm `F-ADAPT`, `F-RULE`, `F-ANALYTICS` đã chạy thực tế). |

### Mục 9 — Báo cáo kiểm thử (`tests/report/`)
| Dòng Checklist | Hạng mục | Tài liệu | Tóm tắt nội dung |
|---:|---|---|---|
| **22** | Báo cáo kiểm thử | [`tests/report/README.md`](README.md) | Báo cáo tổng hợp toàn dự án Sprint 1–3 (tài liệu này) + bảng điền sẵn Checklist dòng 15–26. |
| **23** | Test execution report | [`tests/report/test-execution.md`](test-execution.md) | Báo cáo thực thi chi tiết **100/100 ca Pytest** (5 file), **14/14 xác minh QA**, **19/19 cú pháp Python/JS** và bảng kết quả **55 ca nghiệm thu `TC-01..TC-55`**. |
| **24** | Bug report | [`tests/report/bug-report.md`](bug-report.md) | Báo cáo **8/8 lỗi đã phát hiện & khắc phục** (`BUG-001..BUG-008`, gồm 6 lỗi QA `DEF-01..04, DEF-06, DEF-07` tại `6cc3e2a`) + **5 ghi nhận kỹ thuật nhẹ** (`OBS-01..OBS-05`, gồm rà soát mới Sprint 3). |
| **25** | Evidence | [`tests/report/evidence/`](evidence/README.md) | 3 file log nguyên bản (`pytest-full-run.log` 100/100, `qa-verification-run.log` 14/14, `syntax-check.log` 19/19) + **10 ảnh PNG** (8 màn hình UI thực tế gồm `/practice`, `/results` gợi ý & `/admin/analytics` + 2 dashboard/terminal). |
| **26** | Regression checklist | [`tests/report/regression-checklist.md`](regression-checklist.md) | Danh mục kiểm thử hồi quy **đủ 8 nhóm chức năng Sprint 1–3** (tất cả cổng hồi quy Sprint 3 đã mở khóa & đạt 100%). |

---

## 3. Bảng Tổng hợp sẵn sàng điền vào Checklist (Dòng 15–26 · Commit `2d552da`)

| Dòng | STT | Đầu mục phải giao nộp | Yêu cầu | Hoàn thành | Tỷ lệ | Ghi chú (số liệu thực tế tại commit `2d552da`) | Link sản phẩm |
|---:|---|---|---:|---:|---:|---|---|
| **15** | **8** | **Test** | — | — | — | Kết hợp kiểm thử tự động (**100 ca Pytest** trên 5 file với PostgreSQL 16 `exam_test` + **19 kiểm tra cú pháp** + **14 xác minh QA trực tiếp**) và bộ đặc tả trong `tests/cases/` (55 ca TC-01..55, 28 ca UI, 6 kịch bản E2E, 4 nguồn Test Data). | `tests/; tests/cases/; .github/workflows/ci.yml` |
| **16** | | Test plan | 1 | 1 | 100% | Kế hoạch & quy chuẩn kiểm thử Sprint 1–3, cơ chế bảo vệ DB cô lập `exam_test`, ma trận RBAC 3 vai trò & danh mục **69 route/endpoint** tại `tests/README.md`. | `tests/README.md; tests/conftest.py` |
| **17** | | Functional test case | 59 | 59 | 100% | 59 ca Pytest chức năng & RBAC (29 hàm trong 5 file `tests/test_*.py`, đạt **59/59 Pass** tại `2d552da`) kèm 45 ca đặc tả nghiệp vụ trong `tests/cases/functional-test-cases.md` (**44 Pass**, 1 Partial `TC-30`). | `tests/test_*.py; tests/cases/functional-test-cases.md` |
| **18** | | UI test case | 32 | 32 | 100% | 4 ca Pytest kiểm tra HTML/UX-state + 28 ca UI/Route thủ công (`UI-01..UI-28`) trên 13 template & 7 file JS (`node --check` 7/7 Pass), kèm 8 ảnh chụp giao diện thực tế (gồm `/practice`, `/quiz/results` gợi ý AI, `/admin/analytics`). | `tests/cases/ui-test-cases.md; tests/report/evidence/ui-*.png` |
| **19** | | Integration test case | 37 | 37 | 100% | 37 ca Pytest tích hợp (27 hàm: PostgreSQL 16, DB constraints, Supabase Storage mock, Excel Importer, CLI `seed`, LearningRule recommendation & Admin analytics aggregation — đạt **37/37 Pass**) kèm 15 hạng mục `INT-01..INT-15`. | `tests/test_deva.py; tests/test_material_storage.py; tests/test_sprint3_features.py; tests/cases/integration-test-cases.md` |
| **20** | | Test scenario | 6 | 6 | 100% | 6 kịch bản End-to-End liên phân hệ (`E2E-01` hành trình học viên; `E2E-02` vòng đời nội dung Admin→Learner; `E2E-03` độ tin cậy thi/offline/timeout; `E2E-04` bảo mật đa tầng; `E2E-05` import & migration; **`E2E-06` vòng lặp thích ứng Sprint 3**) đạt **6/6 Pass**. | `tests/cases/test-scenarios.md` |
| **21** | | Test data | 4 | 4 | 100% | 4 nguồn dữ liệu mẫu cô lập không PII thật (`seed_demo()`, fixture `conftest.py` TRUNCATE `exam_test`, bộ Excel/CSV `seed_data/`, fixture Supabase mock) + đủ **11/11 fixture chuẩn** `F-USER..F-RULE` đã kích hoạt. | `tests/cases/test-data.md; app/seed/import_excel.py; tests/conftest.py; seed_data/` |
| **22** | **9** | **Báo cáo kiểm thử** | 1 | 1 | 100% | Báo cáo tổng hợp kiểm thử toàn hệ thống Sprint 1–3 tại `tests/report/README.md` kèm bản Word kiểm duyệt (snapshot commit `2d552da`: **100/100 Pytest Pass**, **53/55 TC Pass**, 0 Fail). | `tests/report/README.md; docs/Bao_Cao_Kiem_Thu_Nhom18_Sprint3.docx` |
| **23** | | Test execution report | 1 | 1 | 100% | Báo cáo thực thi chi tiết **100/100 ca Pytest** theo 5 bộ test (gồm `test_sprint3_features.py`), **14/14 xác minh QA trực tiếp**, **19/19 kiểm tra cú pháp** và bảng kết quả 55 ca nghiệm thu `TC-01..TC-55`. | `tests/report/test-execution.md` |
| **24** | | Bug report | 1 | 1 | 100% | Báo cáo **8/8 lỗi đã phát hiện & sửa** (`BUG-001..BUG-008`, gồm 6 lỗi QA `DEF-01..04, DEF-06, DEF-07` tại `6cc3e2a`) + **5 ghi nhận kỹ thuật nhẹ** (`OBS-01..OBS-05`, gồm `ci.yml` & `update_learning_rule` Sprint 3); **0 lỗi Critical/High mở**. | `tests/report/bug-report.md` |
| **25** | | Evidence | 1 | 1 | 100% | Thư mục bằng chứng `tests/report/evidence/`: 3 file log nguyên bản (`pytest-full-run.log`, `qa-verification-run.log`, `syntax-check.log`), **8 ảnh chụp giao diện thực tế** (`ui-*.png` gồm cả Sprint 3) và 2 ảnh tổng hợp/terminal. | `tests/report/evidence/` |
| **26** | | Regression checklist | 1 | 1 | 100% | Danh mục kiểm thử hồi quy đầy đủ **8 nhóm Sprint 1–3** (CI Gate, Auth/CSRF/RBAC, Library/PDF, Admin CRUD, Exam/Grading/History, DB/Migration/Seed, Adaptive Practice & LearningRule, Admin Analytics) — toàn bộ đã xác nhận đạt trên `2d552da`. | `tests/report/regression-checklist.md` |

---

## 4. Lịch sử Các Đợt Kiểm thử & Commit liên quan

| Ngày | Commit | Tác giả | Nội dung chính |
|---|---|---|---|
| 10/11/2026 | `395765a` | Naemnguu | Khởi tạo nền tảng DB ERD v1, fixtures `tests/conftest.py` và bộ 45 ca `tests/test_deva.py`. |
| 16/11/2026 | `d1b9504` | Naemnguu | Thêm private Supabase PDF storage và bộ 34 ca bảo mật `tests/test_material_storage.py`. |
| 17/11/2026 | `3d04e11` | Nguyễn Ngọc Minh | Vá lỗi `NameError` trong `_material_data` (`display_title`). |
| 20/11/2026 | `4045816` *(nhánh `feature/requirements-traceability`)* | Naemnguu | Chuẩn hóa ma trận truy vết 8 Chức năng · 22 UC · 25 US · 105 AC · 55 ca nghiệm thu `TC-01..TC-55`. |
| 23/11/2026 | `1d92fae` | Nguyễn Ngọc Minh | Triển khai cổng quản trị `/admin`, giao diện làm bài thi/lịch sử và bộ 7 ca `tests/test_admin_and_exam.py`. |
| 24/11/2026 | `34225dd` | Nguyễn Ngọc Minh | Bổ sung GitHub Actions CI (`.github/workflows/ci.yml`), tăng cường bảo mật & bộ 10 ca `tests/test_sprint_acceptance_criteria.py`. |
| 01/12/2026 | `6cc3e2a` | xxHaruu | Khắc phục dứt điểm 6 nhóm lỗi QA Sprint 1–2 (`DEF-01..DEF-04, DEF-06, DEF-07`) trên 6 file mã nguồn & migration. |
| 06/12/2026 | `acae04a` | Nguyễn Ngọc Minh | Bổ sung tài liệu Product Vision vào `docs/requirements/01_BUSINESS_PROBLEM.md` trên `main`. |
| 06/12/2026 | **`2d552da`** | Nguyễn Ngọc Minh | **Hoàn thiện Sprint 3** (`app/common/adaptive.py`, `/practice`, `/api/assessments/<id>/resources`, `LearningRule` CRUD & gợi ý ôn tập, `/admin/analytics` & `tests/test_sprint3_features.py`). |
| 06/12/2026 | **`2d552da`** | QA Nhóm 18 | Kiểm thử nghiệm thu toàn hệ thống Sprint 1–3: **100/100 Pytest PASS**, **14/14 QA Verification PASS**, **19/19 Syntax PASS**, chụp bổ sung 3 ảnh UI Sprint 3 và cập nhật đầy đủ bộ hồ sơ báo cáo. |
