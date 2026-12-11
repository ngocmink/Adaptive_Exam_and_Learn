# Đặc tả Ca kiểm thử Tích hợp (Integration Test Cases)

> **Ánh xạ Checklist:** Dòng **19 — Integration test case** (Mục 8: Test)  
> **Commit kiểm chứng:** `2d552da` (Sprint 1–3)  
> **Kết quả tự động:** **37/37 ca Pytest tích hợp PASS (100%)** trên PostgreSQL 16 thật (`exam_test`) · **15/15 hạng mục tích hợp nâng cao & vận hành PASS** (`INT-01..INT-15`)

---

## 1. Kiểm thử Tích hợp Tự động trên PostgreSQL 16 (37 ca Pytest / 27 hàm)

| STT | File kiểm thử | Hàm kiểm thử (`def test_*`) | Số ca | Phạm vi tích hợp xác minh | Trạng thái |
|---|---|---|---|---|---|
| 1 | `test_deva.py` | `test_extensions_and_models` | 1 | Xác minh 13 bảng chuẩn ERD tồn tại trong SQLAlchemy metadata và 2 PostgreSQL extension `unaccent`, `pg_trgm` đã được kích hoạt | PASS |
| 2 | `test_deva.py` | `test_seed_repeatable_and_passwords_hashed` | 1 | `seed_demo()` chạy lặp idempotent (số lượng bản ghi 13 bảng không đổi), mật khẩu được hash `scrypt`/`pbkdf2` | PASS |
| 3 | `test_deva.py` | `test_unique_correct_and_required_correct` | 1 | Partial unique index `uq_question_options_one_correct` chặn 2 đáp án đúng ở tầng PostgreSQL + `Question.validate_for_use()` chặn 0 đáp án đúng | PASS |
| 4 | `test_deva.py` | `test_selected_option_must_belong_to_question` | 1 | Composite Foreign Key `(selected_option_id, question_id)` trên `attempt_answers` chặn chọn đáp án của câu hỏi khác | PASS |
| 5 | `test_deva.py` | `test_invalid_role_and_email_case` | 1 | CheckConstraint `role IN ('student','teacher','admin')` và chuẩn hóa email không phân biệt hoa/thường (`IntegrityError` khi trùng) | PASS |
| 6 | `test_deva.py` | `test_import_repeatability_and_sequences` | 1 | `import_legacy()` + `reset_sequences()` chạy lặp không nhân bản dữ liệu và cấp phát serial ID tiếp theo an toàn | PASS |
| 7 | `test_deva.py` | `test_import_rejects_invalid_difficulty_atomically` | 1 | Lỗi `difficulty=11` trong `quiz.xlsx` rollback toàn bộ transaction, không để lại dữ liệu rác | PASS |
| 8 | `test_deva.py` | `test_import_plaintext_rejected_and_private_users_opt_in` | 1 | Mặc định không import `users.xlsx`; khi bật `include_users=True` từ chối mật khẩu plaintext và rollback toàn bộ | PASS |
| 9 | `test_deva.py` | `test_import_conflict_does_not_overwrite` | 1 | Phát hiện xung đột độ khó/đáp án khi import lại `quiz.xlsx` → báo lỗi, không ghi đè ngầm dữ liệu đã tồn tại | PASS |
| 10 | `test_deva.py` | `test_seed_cli_requires_passwords_and_repeats` | 1 | Flask CLI `flask seed` bắt buộc đủ 3 biến `DEMO_*_PASSWORD` (thiếu → exit ≠ 0), chạy lặp 2 lần không tạo trùng | PASS |
| 11 | `test_deva.py` | `test_database_reset_guard` | 3 | `validate_test_database()` chặn reset khi trùng DB dev, khi `DATABASE_URL` trỏ `exam_test`, hoặc khi dùng SQLite | PASS |
| 12 | `test_deva.py` | `test_test_reset_requires_acknowledgement` | 1 | Từ chối `TRUNCATE` nếu thiếu cờ xác nhận tường minh `ALLOW_TEST_DB_RESET=yes` | PASS |
| 13 | `test_deva.py` | `test_successful_hash_import_and_sequence_after_explicit_id` | 1 | Import user có sẵn hash hợp lệ (`werkzeug`), đặt explicit `id=100` rồi `reset_sequences()` cấp phát ID tiếp theo `> 100` | PASS |
| 14 | `test_material_storage.py` | `test_database_enforces_complete_file_location` | 4 | CheckConstraint `ck_materials_storage_pair` & `ck_materials_file_source` trên PostgreSQL chặn mọi tổ hợp thiếu `storage_bucket`/`storage_path`/`file_url` | PASS |
| 15 | `test_material_storage.py` | `test_signer_encodes_path_and_uses_bounded_expiry` | 1 | `create_pdf_url()` mã hóa URL an toàn ký tự đặc biệt (`#`, khoảng trắng) và giới hạn `expiresIn=3600` | PASS |
| 16 | `test_material_storage.py` | `test_signer_rejects_invalid_upstream_urls` | 5 | Từ chối 5 phản hồi `signedURL` độc hại/sai origin/sai bucket/rỗng/null → ném `StorageError` | PASS |
| 17 | `test_material_storage.py` | `test_transport_uses_server_key_only_in_apikey_header` | 1 | `storage_json()` chỉ gửi `SUPABASE_SECRET_KEY` qua header `Apikey`, không gửi `Authorization`, không gắn vào URL, có `timeout` số nguyên | PASS |
| 18 | `test_material_storage.py` | `test_upstream_failure_does_not_leak_details` | 2 | Khi Supabase trả `URLError` hoặc `HTTPError 403` chứa chuỗi nhạy cảm → trả `502`, tuyệt đối không lộ chi tiết upstream hay khóa | PASS |
| 19 | `test_material_storage.py` | `test_missing_storage_configuration` | 1 | Thiếu cấu hình `SUPABASE_SECRET_KEY` → trả `503 Service Unavailable` có kiểm soát | PASS |
| 20 | `test_material_storage.py` | `test_static_route_cannot_escape_asset_root` | 1 | Chặn path traversal `/static/asset/../config.py` & `/static/pdf/../../config.py` → `404` | PASS |
| 21 | `test_material_storage.py` | `test_render_connection_url_uses_installed_driver` | 1 | `config.normalize_database_url()` tự động chuyển `postgresql://` của Render thành `postgresql+psycopg://` | PASS |
| 22 | `test_admin_and_exam.py` | `test_admin_question_inplace_option_update_with_attempt_answer` | 1 | Cập nhật nội dung & đáp án đúng của câu hỏi in-place khi đã có `AttemptAnswer` tham chiếu FK — bảo toàn Option IDs và `uq_question_options_one_correct` | PASS |
| 23 | `test_sprint_acceptance_criteria.py` | `test_ac_1_4_erd_models_and_relationships` | 1 | Xác minh toàn bộ tập 13 bảng ERD khớp chính xác thiết kế giữa SQLAlchemy models và Alembic migrations | PASS |
| 24 | `test_sprint_acceptance_criteria.py` | `test_ac_1_9_end_to_end_admin_update_reflected_to_learner` | 1 | Tích hợp chéo Admin → DB → Learner: tạo/sửa tài liệu phản ánh ngay sang learner; tắt môn học ẩn đồng bộ tài liệu và đề thi | PASS |
| 25 | `test_sprint_acceptance_criteria.py` | `test_ac_2_7_batch_resync_after_offline_and_history_accuracy` | 1 | Tích hợp đồng bộ hàng loạt đáp án sau mất mạng → nộp bài → tính điểm `100.0%` → khớp lịch sử `/api/attempts` | PASS |
| 26 | `test_sprint3_features.py` | `test_result_analysis_learning_rules_reasons_edge_cases_and_privacy` | 1 | Tích hợp kết quả chấm điểm + `LearningRule` CRUD + động cơ gợi ý (`recommendations_ready` / `no_review_needed` / `no_matching_content`) + quyền riêng tư học viên | PASS |
| 27 | `test_sprint3_features.py` | `test_admin_analytics_metrics_distribution_hardest_items_and_rbac` | 1 | Tích hợp tổng hợp SQL đa bảng (`/api/admin/analytics`: Attempts, AttemptAnswers, Questions, Assessments, Subjects) + tự chốt phiên hết hạn + RBAC 401/403/302 | PASS |

**Tổng tự động tích hợp:** **27 hàm `def test_*` → 37/37 ca PASS (100%)**.

---

## 2. Hạng mục Tích hợp Bổ sung & Hạ tầng (`INT-01..INT-15`)

| Mã | Hạng mục tích hợp | Mô tả kiểm chứng | Truy vết TC | Bằng chứng (`6cc3e2a`) | Trạng thái |
|---|---|---|---|---|---|
| **INT-01** | Flask-WTF CSRF Protection | Bật `WTF_CSRF_ENABLED=True`, kiểm tra POST thiếu token bị từ chối `400`, lấy token qua `GET /api/csrf` và gửi qua `X-CSRF-Token` thành công `200` | TC-06 | `qa-verification-run.log` (`QA-01`) | **PASS** |
| **INT-02** | Session Invalidation sau Logout | Sau `POST /api/auth/logout`, cookie cũ gọi `GET /api/auth/me` trả `401` | TC-06 | `qa-verification-run.log` (`QA-01`) | **PASS** |
| **INT-03** | Alembic Upgrade từ DB rỗng | Chạy `flask db upgrade` đủ 4 revision (`8c3d02867120` → `20261116_01`) trên `exam_test` trắng | TC-52 | `pytest-full-run.log` (`conftest.py::application`) | **PASS** |
| **INT-04** | Alembic Downgrade & Re-Upgrade | Chạy `downgrade('20261115_01')` rồi `upgrade('head')` xác minh bản vá `op.f()` tại `6cc3e2a` | TC-52 | `qa-verification-run.log` (`QA-12`) | **PASS** |
| **INT-05** | `import_database_excel` lặp đổi đáp án đúng | Import workbook chuẩn hóa 2 lần liên tiếp có đổi `is_correct` từ đáp án 1 → 2 không vi phạm `uq_question_options_one_correct` | TC-51 | `qa-verification-run.log` (`QA-11`) | **PASS** |
| **INT-06** | PostgreSQL `unaccent` + Literal LIKE Escape | Tìm kiếm `%` và `_` trên `/api/materials` & `/api/assessments` sau bản vá `_escape_like()` tại `6cc3e2a` | TC-13 | `qa-verification-run.log` (`QA-04`) | **PASS** |
| **INT-07** | Multi-Lesson Material Query | Tài liệu liên kết nhiều bài học (`L1` & `L4`) lọc theo `lesson_id=L4` không gặp lỗi trùng alias SQL | TC-14 | `qa-verification-run.log` (`QA-04`) | **PASS** |
| **INT-08** | Cross-Subject Assessment Guard | Tạo/cập nhật đề thi môn `S1` kèm câu hỏi môn `S2` bị chặn `400` tại tầng service trước khi ghi DB | TC-29 | `qa-verification-run.log` (`QA-06`) | **PASS** |
| **INT-09** | Historical Review & Soft-Delete Integrity | Ẩn mềm câu hỏi sau khi học viên đã nộp bài vẫn giữ đủ 4 thẻ xem lại tại `/quiz/results` | TC-38 | `qa-verification-run.log` (`QA-09`) | **PASS** |
| **INT-10** | Closed-Tab Expiry Auto-Finalization | Phiên thi hết hạn khi học viên đóng tab được `finalize_all_expired_attempts()` tự động chốt khi quản trị mở `/api/admin/overview` | TC-37 | `test_ac_2_4` | **PASS** |
| **INT-11** | Health Check & Cloud Config (`render.yaml`, `Dockerfile`) | `GET /health` trả `200 {"service": "adaptive-exam"}`; `normalize_database_url` chuẩn hóa URL PostgreSQL | TC-53 | `qa-verification-run.log` (`QA-12`), `test_render_connection_url_uses_installed_driver` | **PASS** *(lưu ý `OBS-02`)* |
| **INT-12** | GitHub Actions CI Pipeline (`.github/workflows/ci.yml`) | Pipeline tự động chạy PostgreSQL 16 service, `py_compile`, `node --check` và `pytest -q` trên mỗi push/PR nhánh `main` | TC-53 | `syntax-check.log` + `.github/workflows/ci.yml` | **PASS** *(lưu ý `OBS-04`)* |
| **INT-13** | CSRF thật trên Sprint 3 Adaptive API | `POST /api/practice/start` khi bật `WTF_CSRF_ENABLED=True` trả `400` khi thiếu token và `201` khi có `X-CSRF-Token` | TC-48 | `qa-verification-run.log` (`QA-13`) | **PASS** |
| **INT-14** | Bảo vệ ranh giới `LearningRule` & Adaptive Engine | Chặn tiền tố nội bộ `__assessment_` (`400`), chặn gắn tài liệu khác môn (`400`), kẹp biên trình độ `[1.0, 10.0]` | TC-47, 49 | `qa-verification-run.log` (`QA-14`) | **PASS** |
| **INT-15** | RBAC chặn `student` trên API quản trị Sprint 3 | Học viên gọi `/api/admin/learning-rules` (GET/POST) và `/api/admin/analytics` nhận `403 Forbidden` | TC-49, 50 | `qa-verification-run.log` (`QA-15`) | **PASS** |
