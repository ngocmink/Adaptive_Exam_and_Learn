# Hồ sơ Bằng chứng Kiểm thử (Test Evidence) — Hệ thống VISE

- **Mã học phần / Nhóm**: `172880` — Nhóm 18
- **Dự án**: Adaptive Exam and Learn (`VISE`)
- **Ánh xạ Checklist**: Dòng **25 — Evidence** (Mục 9: Báo cáo kiểm thử)
- **Commit kiểm chứng mới nhất**: `458f98fff0ae7f979c5d61773cd5b388d1831af6` (`458f98f` trên `main`, ngày `14/12/2026`)
- **Môi trường thu thập**: PostgreSQL `16-alpine` cô lập (`exam_test` tại `127.0.0.1:55433`) · Python `3.13.12` · `pytest 9.2.0` · Node.js `v24.19.0` · Chrome Headless `1440px`

---

## 1. Quy tắc Cô lập & Bảo mật Bằng chứng (Isolation & Redaction Policy)

1. Toàn bộ nhật ký chạy kiểm thử và ảnh chụp màn hình trong hồ sơ này đều được thu thập trên cơ sở dữ liệu kiểm thử cô lập **`exam_test`** (được bảo vệ bởi chốt chặn 5 lớp `validate_test_database()` trong `tests/conftest.py`), không can thiệp vào dữ liệu vận hành trên Render.
2. Không lưu trữ mật khẩu thật, `SECRET_KEY`, `SUPABASE_SECRET_KEY`, token URL ký sẵn còn hiệu lực hoặc dữ liệu cá nhân thật (PII) trong bất kỳ file log hay hình ảnh nào.
3. Để giảng viên có thể chấm điểm **cả trực tuyến trên GitHub lẫn ngoại tuyến (offline)** mà không phụ thuộc vào phiên đăng nhập GitHub Actions, toàn bộ log `pytest -v` nguyên bản và ảnh chụp thực tế được lưu trực tiếp trong repository.

---

## 2. Danh mục Tệp Nhật ký Kiểm thử Nguyên bản (Raw Execution Logs)

| STT | Tệp nhật ký trong Repository | Nội dung bằng chứng | Kết quả ghi nhận |
| :---: | --- | --- | :---: |
| 1 | `docs/testing/evidence/pytest-full-run.log` *(lưu cục bộ)* | Log nguyên bản chạy `pytest -v --tb=short --durations=10` trên nhánh `main` (commit `458f98f`, ngày `14/12/2026`) qua toàn bộ 5 file test (`100` ca). | **`100 passed in 52.47s`** (`0` Fail) |
| 2 | `tests/report/evidence/qa-verification-run.log` *(lưu cục bộ)* | Nhật ký xác minh trực tiếp **14 hạng mục QA (`QA-01..QA-15`)**: bật `WTF_CSRF_ENABLED=True`, chống leo thang quyền, hồi quy 6 lỗi `6cc3e2a`, kẹp biên thích ứng `[1.0, 10.0]`, chấm điểm trọng số và Alembic `downgrade`/`upgrade`. | **`14/14 PASS`** (+ `OBS-01`) |
| 3 | `tests/report/evidence/syntax-check.log` *(lưu cục bộ)* | Nhật ký kiểm tra tĩnh cú pháp `python -m py_compile` (12 module Python) và `node --check` (7 tệp JavaScript, gồm `app/common/adaptive.py` & `js/practice.js`). | **`19/19 PASS`** (exit code `0`) |
| 4 | [.github/workflows/ci.yml](../../.github/workflows/ci.yml) | Workflow GitHub Actions CI tự động dựng container `postgres:16-alpine`, tạo DB `exam_test` (`unaccent`, `pg_trgm`), kiểm tra cú pháp Python/JS và chạy `pytest` trên mọi lượt push/PR vào `main`. | **CI Pipeline Active** |

---

## 3. Bằng chứng Tổng hợp & Terminal Thực thi `pytest -v` (`100 / 100 PASSED`)

### 3.1. Hình ảnh Tổng hợp Kết quả Kiểm thử & Màn hình Terminal

![Bảng tổng hợp kết quả kiểm thử tự động & nghiệm thu Sprint 1-3](../../tests/report/evidence/pytest-summary-report.png)

![Ảnh chụp Terminal chạy pytest -v đạt 100 passed và kiểm chứng QA](../../tests/report/evidence/pytest-terminal-capture.png)

### 3.2. Trích xuất Nhật ký Thực thi `pytest -v` Thực tế (`14/12/2026` · Commit `458f98f`)

*(Tệp log đầy đủ 129 dòng `docs/testing/evidence/pytest-full-run.log` được lưu cục bộ, không đẩy lên Git)*

```text
# Commit: 458f98fff0ae7f979c5d61773cd5b388d1831af6 (458f98f) | Branch: main
# Command: ALLOW_TEST_DB_RESET=yes pytest -v --tb=short --durations=10
# Database: PostgreSQL 16-alpine (isolated exam_test on 127.0.0.1:55433)
# Date: 2026-12-14 19:10:40 +0700

============================= test session starts =============================
platform win32 -- Python 3.13.12, pytest-9.2.0, pluggy-1.7.0
rootdir: D:\btl_CNPM\Adaptive_Exam_and_Learn
configfile: pytest.ini
testpaths: tests
collecting ... collected 100 items

tests/test_admin_and_exam.py::test_admin_pages_and_overview_access PASSED [  1%]
tests/test_admin_and_exam.py::test_admin_subject_and_lesson_crud PASSED  [  2%]
tests/test_admin_and_exam.py::test_admin_material_lesson_link_and_toggle PASSED [  3%]
tests/test_admin_and_exam.py::test_admin_question_inplace_option_update_with_attempt_answer PASSED [  4%]
tests/test_admin_and_exam.py::test_admin_assessment_detail_and_user_role_management PASSED [  5%]
tests/test_admin_and_exam.py::test_exam_autosave_resume_submit_and_history PASSED [  6%]
tests/test_admin_and_exam.py::test_expired_attempt_auto_submits PASSED   [  7%]
tests/test_deva.py::test_seed_repeatable_and_passwords_hashed PASSED     [  8%]
tests/test_deva.py::test_role_permissions[/api/admin/questions-admin-200] PASSED [  9%]
...
tests/test_deva.py::test_accent_insensitive_search_and_literal_wildcard PASSED [ 31%]
tests/test_deva.py::test_unique_correct_and_required_correct PASSED      [ 32%]
tests/test_deva.py::test_selected_option_must_belong_to_question PASSED  [ 33%]
...
tests/test_material_storage.py::test_anonymous_cannot_sign PASSED        [ 53%]
tests/test_material_storage.py::test_reader_uses_authorized_endpoint PASSED [ 60%]
tests/test_material_storage.py::test_legacy_pdf_url_still_works PASSED   [ 61%]
tests/test_material_storage.py::test_signer_encodes_path_and_uses_bounded_expiry PASSED [ 75%]
tests/test_material_storage.py::test_static_route_cannot_escape_asset_root PASSED [ 85%]
tests/test_material_storage.py::test_render_connection_url_uses_installed_driver PASSED [ 86%]
tests/test_sprint3_features.py::test_adaptive_practice_level_adjustment_no_repeat_and_exhaustion PASSED [ 87%]
tests/test_sprint3_features.py::test_assessment_classification_materials_related_topics_and_visibility PASSED [ 88%]
tests/test_sprint3_features.py::test_result_analysis_learning_rules_reasons_edge_cases_and_privacy PASSED [ 89%]
tests/test_sprint3_features.py::test_admin_analytics_metrics_distribution_hardest_items_and_rbac PASSED [ 90%]
tests/test_sprint_acceptance_criteria.py::test_ac_1_4_erd_models_and_relationships PASSED [ 91%]
tests/test_sprint_acceptance_criteria.py::test_ac_1_6_auth_register_login_role_redirect_and_password_hash PASSED [ 92%]
tests/test_sprint_acceptance_criteria.py::test_ac_1_7_library_search_subject_lesson_filter_metadata_and_pagination PASSED [ 93%]
tests/test_sprint_acceptance_criteria.py::test_ac_1_8_admin_teacher_crud_and_rbac PASSED [ 94%]
tests/test_sprint_acceptance_criteria.py::test_ac_1_9_end_to_end_admin_update_reflected_to_learner PASSED [ 95%]
tests/test_sprint_acceptance_criteria.py::test_ac_2_1_ux_states_present_in_templates_and_scripts PASSED [ 96%]
tests/test_sprint_acceptance_criteria.py::test_ac_2_3_exam_ownership_reload_persistence_and_locked_after_submit_or_timeout PASSED [ 97%]
tests/test_sprint_acceptance_criteria.py::test_ac_2_4_submit_autosubmit_closed_page_server_grading_and_idempotency PASSED [ 98%]
tests/test_sprint_acceptance_criteria.py::test_ac_2_5_results_metrics_explanations_and_privacy PASSED [ 99%]
tests/test_sprint_acceptance_criteria.py::test_ac_2_7_batch_resync_after_offline_and_history_accuracy PASSED [100%]

============================ 100 passed in 52.47s =============================
```

---

## 4. Bằng chứng Hình ảnh Chạy Thực tế các Luồng Giao diện Chính (`UI Evidence`)

| STT | Màn hình / Route | Ca UI kiểm chứng | Tệp ảnh trong Repo | Nội dung bằng chứng |
| :---: | --- | --- | --- | --- |
| 1 | `GET /login` | `UI-01`, `UI-02` | [ui-login.png](../../tests/report/evidence/ui-login.png) | Form đăng nhập/chuyển đăng ký, kiểm tra đầu vào và điều hướng theo vai trò. |
| 2 | `GET /account` | `UI-03` .. `UI-06` | [ui-account.png](../../tests/report/evidence/ui-account.png) | Không gian học viên: tìm kiếm/lọc kho học liệu PDF, danh mục đề thi kèm tài liệu bổ trợ & nút mở Luyện tập thích ứng. |
| 3 | `GET /reading?id=<id>` | `UI-07`, `UI-AUTO-03..04` | Xác minh DOM & Signed Redirect (`test_material_storage.py`) | Trình đọc `templates/material_reader.html` nhúng luồng xác thực `/api/materials/<id>/file` (`302` Signed URL `3600s`, `Cache-Control: private, no-store`). |
| 4 | `GET /quiz?id=1` | `UI-08` .. `UI-11` | [ui-quiz.png](../../tests/report/evidence/ui-quiz.png) | Màn hình làm bài thi có bấm giờ, render MathJax, chỉ báo `✓ Đã lưu tự động` và bảng điều hướng câu hỏi. |
| 5 | `GET /practice` | `UI-12` .. `UI-14` | [ui-practice.png](../../tests/report/evidence/ui-practice.png) | Màn hình **Luyện tập thích ứng (Sprint 3)**: hồ sơ trình độ `5.0/10` (`Trung bình`), bộ lọc môn/bài học/chủ đề và cấu hình số câu mục tiêu. |
| 6 | `GET /quiz/results` | `UI-15`, `UI-16` | [ui-results.png](../../tests/report/evidence/ui-results.png) | Trang kết quả chi tiết (`66.7/100`, `ĐẠT YÊU CẦU`) kèm khối **Phân tích chủ đề yếu & Gợi ý ôn tập từ `LearningRule` (Sprint 3)**. |
| 7 | `GET /history` | `UI-03`, `E2E-02` | [ui-history.png](../../tests/report/evidence/ui-history.png) | Lịch sử làm bài cá nhân với 4 chỉ số KPI tổng hợp, bộ lọc trạng thái và nút `Tiếp tục làm` / `Xem lại bài làm`. |
| 8 | `GET /admin` | `UI-17` .. `UI-19` | [ui-admin.png](../../tests/report/evidence/ui-admin.png) | Cổng quản trị `VISE ADMIN` (SB Admin 2): thẻ KPI tổng quan, biểu đồ hoạt động 7 ngày và các phân hệ CRUD nội dung / `LearningRule`. |
| 9 | `GET /admin/analytics` | `UI-20`, `E2E-05` | [ui-admin-analytics.png](../../tests/report/evidence/ui-admin-analytics.png) | Trang **Thống kê học tập & Ngân hàng câu hỏi (Sprint 3)**: tỷ lệ hoàn thành, phân bố điểm 5 khoảng, độ phủ câu hỏi và bảng câu hỏi/chủ đề sai nhiều nhất. |

### 4.1. Luồng Học viên: Đăng nhập → Kho Học tập → Thi Cố định → Luyện tập Thích ứng → Kết quả & Gợi ý Ôn tập

![Màn hình Đăng nhập /login](../../tests/report/evidence/ui-login.png)

![Không gian Học tập & Kho Tài liệu /account](../../tests/report/evidence/ui-account.png)

![Màn hình Làm bài thi bấm giờ & Autosave /quiz](../../tests/report/evidence/ui-quiz.png)

![Màn hình Luyện tập Thích ứng theo trình độ /practice (Sprint 3)](../../tests/report/evidence/ui-practice.png)

![Trang Kết quả & Gợi ý Ôn tập theo LearningRule /quiz/results (Sprint 3)](../../tests/report/evidence/ui-results.png)

![Trang Lịch sử làm bài cá nhân /history](../../tests/report/evidence/ui-history.png)

### 4.2. Luồng Giảng viên & Quản trị viên: Dashboard Quản trị & Thống kê Học tập Nâng cao

![Cổng Quản trị Nội dung VISE Admin /admin](../../tests/report/evidence/ui-admin.png)

![Bảng điều khiển Thống kê Học tập & Ngân hàng Câu hỏi /admin/analytics (Sprint 3)](../../tests/report/evidence/ui-admin-analytics.png)

---

## 5. Hướng dẫn Tái lập Toàn bộ Bằng chứng (Reproducibility Guide)

```powershell
# 1. Khởi động container PostgreSQL 16 (chứa DB cô lập exam_test)
docker compose up -d db --wait

# 2. Kiểm tra tĩnh cú pháp Python (12 files) & JavaScript (7 files)
python -m py_compile app/__init__.py app/admin/routes.py app/admin/read_routes.py app/library/routes.py app/auth/routes.py app/subject_routes.py app/common/decorators.py app/common/model_registry.py app/common/material_storage.py app/common/adaptive.py app/seed/import_excel.py app/seed/import_database_excel.py
node --check js/admin.js js/quiz.js js/account.js js/auth.js js/library.js js/main.js js/practice.js

# 3. Thực thi toàn bộ 100 ca kiểm thử tự động Pytest trên exam_test
$env:ALLOW_TEST_DB_RESET = 'yes'
pytest -v --tb=short --durations=10
```
