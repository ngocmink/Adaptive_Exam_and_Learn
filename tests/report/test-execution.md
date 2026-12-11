# Báo cáo Thực thi Kiểm thử (Test Execution Report — Sprint 1–3)

> **Ánh xạ Checklist:** Dòng **23 — Test execution report** (Mục 9: Báo cáo kiểm thử)  
> **Commit thực thi:** `2d552da` (`2d552dae14759f9365f03d4ced81d562eeb02daf` — Hoàn thiện Sprint 3)  
> **Ngày thực thi:** 06/12/2026  
> **Môi trường:** Windows 11 · Python `3.13.12` · Pytest `9.2.0` · Node.js `v24.19.0` · PostgreSQL `16-alpine` (`exam_test`, schema revision `20261116_01`, 13 bảng ERD)  
> **Log nguyên bản:** [`evidence/pytest-full-run.log`](evidence/pytest-full-run.log), [`evidence/qa-verification-run.log`](evidence/qa-verification-run.log), [`evidence/syntax-check.log`](evidence/syntax-check.log)

---

## 1. Tổng quan Kết quả Thực thi Tự động (Pytest — 100/100 PASSED)

Lệnh thực thi:
```powershell
$env:ALLOW_TEST_DB_RESET='yes'
pytest -v --tb=short --durations=10
```

| Bộ kiểm thử (File) | Số hàm `def test_*` | Số ca thực thi | Pass | Fail | Skipped | Tỷ lệ đạt | Phân bổ loại ca |
|---|---:|---:|---:|---:|---:|---:|---|
| `tests/test_deva.py` | 23 | **45** | **45** | 0 | 0 | **100%** | 30 Functional · 15 Integration |
| `tests/test_material_storage.py` | 16 | **34** | **34** | 0 | 0 | **100%** | 17 Functional · 1 UI · 16 Integration |
| `tests/test_sprint_acceptance_criteria.py` | 10 | **10** | **10** | 0 | 0 | **100%** | 5 Functional · 2 UI · 3 Integration |
| `tests/test_admin_and_exam.py` | 7 | **7** | **7** | 0 | 0 | **100%** | 5 Functional · 1 UI · 1 Integration |
| **`tests/test_sprint3_features.py` *(Mới — S3)*** | **4** | **4** | **4** | 0 | 0 | **100%** | **2 Functional · 2 Integration** |
| **TỔNG CỘNG PYTEST** | **60** | **100** | **100** | **0** | **0** | **100%** | **59 Functional · 4 UI · 37 Integration** |

- **Tổng thời gian chạy:** `61.50 giây` (`0:01:01`) trên PostgreSQL 16 thật (mỗi ca tự `TRUNCATE 13 bảng RESTART IDENTITY CASCADE`).
- **Ca chậm nhất (Top 3 call):** `test_result_analysis_learning_rules_reasons_edge_cases_and_privacy` (`1.38s`), `test_assessment_classification_materials_related_topics_and_visibility` (`1.12s`), `test_adaptive_practice_level_adjustment_no_repeat_and_exhaustion` (`1.01s`).

---

## 2. Chi tiết Thực thi từng Bộ Pytest

### 2.1. `tests/test_sprint3_features.py` — Bộ kiểm thử Sprint 3 mới (4/4 PASSED)
| # | Tên ca kiểm thử | Ánh xạ WBS / TC | Nội dung xác minh chi tiết | Kết quả |
|---:|---|---|---|---|
| 1 | `test_adaptive_practice_level_adjustment_no_repeat_and_exhaustion` | WBS 3.1, 3.2 · `TC-47`, `TC-48` | Xác nhận giữ nguyên 13 bảng ERD; trình độ khởi đầu `5.0`; chọn câu theo chủ đề/trình độ gần nhất; trả lời đúng tăng trình độ & lên câu khó hơn (`7.0`), sai giảm trình độ (`3.0`); không lặp câu; cạn kho kết thúc an toàn (`pool_exhausted`); kết thúc sớm (`/finish`); ẩn container `__ADAPTIVE_ENGINE__` khỏi danh sách đề công khai; **thi cố định `/quiz` không thoái lui**; chặn học viên khác tác động phiên (`404`). | **PASSED** |
| 2 | `test_assessment_classification_materials_related_topics_and_visibility` | WBS 3.3 · `TC-46` | Giảng viên gắn `topic`, `lesson_ids`, `material_ids` khi tạo/sửa đề thi; danh sách `/api/admin/assessments` giữ nguyên hợp đồng (không lộ mảng `questions`) và trả `material_count`; anonymous gọi `/api/assessments/<id>/resources` bị chặn `401`; học viên xem đúng tài liệu mở được (`/reading`, `/api/materials/<id>/file`) và chủ đề liên quan (ẩn bài `archived`); lọc `/api/assessments?lesson_id=...` chính xác; tắt tài liệu ẩn tức thời khỏi tài nguyên đề. | **PASSED** |
| 3 | `test_result_analysis_learning_rules_reasons_edge_cases_and_privacy` | WBS 3.4 · `TC-49` | CRUD `LearningRule` (`/api/admin/learning-rules`); (1) bài yếu kích hoạt quy tắc & gợi ý tài liệu + bài luyện kèm lý do rõ (`"LearningRule"`); (2) bài đúng `100%` trả `status_code="no_review_needed"`; (3) bài yếu môn chưa có tài liệu/đề luyện trả `status_code="no_matching_content"` + đề xuất luyện thích ứng; `/api/recommendations` tổng hợp cho học viên; học viên khác gọi `/api/attempts/<id>/recommendations` bị chặn `404`. | **PASSED** |
| 4 | `test_admin_analytics_metrics_distribution_hardest_items_and_rbac` | WBS 3.5 · `TC-50` | RBAC chặn anonymous (`401`) và học viên (`403` API / `302` trang `/admin/analytics`); khớp chính xác `started_attempts=3`, `completed_attempts=2`, `in_progress_attempts=1`, `completion_rate=66.7%`, `average_score=75.0`, `pass_rate=100.0%`, phân bố 5 khoảng điểm (`40 - 60: 1`, `80 - 100: 1`), sử dụng ngân hàng câu hỏi (`total=3`, `used=2`, `answered=2`, `unused=1`), xếp hạng câu hỏi & chủ đề sai cao nhất (`Grammar`, `wrong_rate=50.0%`, `answer_count=2`). | **PASSED** |

### 2.2. `tests/test_admin_and_exam.py` (7/7 PASSED)
| # | Tên ca kiểm thử | Kết quả |
|---:|---|---|
| 1 | `test_admin_pages_and_overview_access` | PASSED |
| 2 | `test_admin_subject_and_lesson_crud` | PASSED |
| 3 | `test_admin_material_lesson_link_and_toggle` | PASSED |
| 4 | `test_admin_question_inplace_option_update_with_attempt_answer` | PASSED |
| 5 | `test_admin_assessment_detail_and_user_role_management` | PASSED |
| 6 | `test_exam_autosave_resume_submit_and_history` | PASSED |
| 7 | `test_expired_attempt_auto_submits` | PASSED |

### 2.3. `tests/test_deva.py` (45/45 PASSED)
| # | Nhóm hàm kiểm thử | Số ca mở rộng | Kết quả |
|---:|---|---:|---|
| 1 | `test_seed_repeatable_and_passwords_hashed` | 1 | PASSED |
| 2 | `test_role_permissions` (`questions`, `materials`, `assessments` × `admin`, `teacher`, `student`) | 9 | 9/9 PASSED |
| 3 | `test_anonymous_and_forged_role` | 1 | PASSED |
| 4 | `test_question_detail_and_flask_login_session` | 1 | PASSED |
| 5 | `test_filters_pagination_and_stable_order` | 1 | PASSED |
| 6 | `test_bad_filters` (7 query sai) | 7 | 7/7 PASSED |
| 7 | `test_inactive_and_subject_counts` (`materials`, `assessments`) | 2 | 2/2 PASSED |
| 8 | `test_subject_visibility_and_assessment_metadata` | 1 | PASSED |
| 9 | `test_accent_insensitive_search_and_literal_wildcard` | 1 | PASSED |
| 10 | `test_unique_correct_and_required_correct` | 1 | PASSED |
| 11 | `test_selected_option_must_belong_to_question` | 1 | PASSED |
| 12 | `test_invalid_role_and_email_case` | 1 | PASSED |
| 13 | `test_import_repeatability_and_sequences` | 1 | PASSED |
| 14 | `test_import_rejects_invalid_difficulty_atomically` | 1 | PASSED |
| 15 | `test_import_plaintext_rejected_and_private_users_opt_in` | 1 | PASSED |
| 16 | `test_import_conflict_does_not_overwrite` | 1 | PASSED |
| 17 | `test_seed_cli_requires_passwords_and_repeats` | 1 | PASSED |
| 18 | `test_extensions_and_models` | 1 | PASSED |
| 19 | `test_database_reset_guard` (3 tổ hợp URI không hợp lệ) | 3 | 3/3 PASSED |
| 20 | `test_numeric_difficulty_rejects_invalid_filter` (`0`, `11`, `NaN`, `Infinity`, `easy`, `true`) | 6 | 6/6 PASSED |
| 21 | `test_numeric_difficulty_fractional_filter_and_bounds` | 1 | PASSED |
| 22 | `test_test_reset_requires_acknowledgement` | 1 | PASSED |
| 23 | `test_successful_hash_import_and_sequence_after_explicit_id` | 1 | PASSED |

### 2.4. `tests/test_material_storage.py` (34/34 PASSED)
| # | Nhóm hàm kiểm thử | Số ca mở rộng | Kết quả |
|---:|---|---:|---|
| 1 | `test_anonymous_cannot_sign` | 1 | PASSED |
| 2 | `test_active_content_available_to_authenticated_roles` (`admin`, `teacher`, `student`) | 3 | 3/3 PASSED |
| 3 | `test_unavailable_content_never_signed` (`material`, `subject`, `missing`) | 3 | 3/3 PASSED |
| 4 | `test_reader_uses_authorized_endpoint` | 1 | PASSED |
| 5 | `test_legacy_pdf_url_still_works` | 1 | PASSED |
| 6 | `test_admin_can_attach_and_replace_storage_source` | 1 | PASSED |
| 7 | `test_student_cannot_attach_storage_source` | 1 | PASSED |
| 8 | `test_admin_rejects_invalid_source` (`body0..body6`) | 7 | 7/7 PASSED |
| 9 | `test_database_enforces_complete_file_location` (`changes0..changes3`) | 4 | 4/4 PASSED |
| 10 | `test_signer_encodes_path_and_uses_bounded_expiry` | 1 | PASSED |
| 11 | `test_signer_rejects_invalid_upstream_urls` (5 URL độc hại/rỗng) | 5 | 5/5 PASSED |
| 12 | `test_transport_uses_server_key_only_in_apikey_header` | 1 | PASSED |
| 13 | `test_upstream_failure_does_not_leak_details` (`URLError`, `HTTPError 403`) | 2 | 2/2 PASSED |
| 14 | `test_missing_storage_configuration` | 1 | PASSED |
| 15 | `test_static_route_cannot_escape_asset_root` | 1 | PASSED |
| 16 | `test_render_connection_url_uses_installed_driver` | 1 | PASSED |

### 2.5. `tests/test_sprint_acceptance_criteria.py` (10/10 PASSED)
| # | Tên ca kiểm thử | Ánh xạ WBS | Kết quả |
|---:|---|---|---|
| 1 | `test_ac_1_4_erd_models_and_relationships` | WBS 1.4 | PASSED |
| 2 | `test_ac_1_6_auth_register_login_role_redirect_and_password_hash` | WBS 1.6 | PASSED |
| 3 | `test_ac_1_7_library_search_subject_lesson_filter_metadata_and_pagination` | WBS 1.7 | PASSED |
| 4 | `test_ac_1_8_admin_teacher_crud_and_rbac` | WBS 1.8 | PASSED |
| 5 | `test_ac_1_9_end_to_end_admin_update_reflected_to_learner` | WBS 1.9 | PASSED |
| 6 | `test_ac_2_1_ux_states_present_in_templates_and_scripts` | WBS 2.1 | PASSED |
| 7 | `test_ac_2_3_exam_ownership_reload_persistence_and_locked_after_submit_or_timeout` | WBS 2.3 | PASSED |
| 8 | `test_ac_2_4_submit_autosubmit_closed_page_server_grading_and_idempotency` | WBS 2.4 | PASSED |
| 9 | `test_ac_2_5_results_metrics_explanations_and_privacy` | WBS 2.5 | PASSED |
| 10 | `test_ac_2_7_batch_resync_after_offline_and_history_accuracy` | WBS 2.7 | PASSED |

---

## 3. Kết quả Kiểm chứng QA Trực tiếp (14/14 PASS + 1 `OBS-01`) & Cú pháp (19/19 PASS)

### 3.1. Kiểm chứng QA Trực tiếp trên `exam_test` (Commit `2d552da`)
Nguồn log: [`evidence/qa-verification-run.log`](evidence/qa-verification-run.log)

| Mã kiểm chứng | Hạng mục & Truy vết | Kết quả thực tế ghi nhận | Trạng thái |
|---|---|---|---|
| **QA-01** | CSRF bật thật (`WTF_CSRF_ENABLED=True`) + Logout (`TC-06`) | Thiếu token → `400`; có `X-CSRF-Token` → `200`; `/api/auth/me` khi login → `200`; sau `logout` → `401`. | **PASS** |
| **QA-02** | Đăng ký & Chống leo thang quyền (`TC-01..03`) | Gửi `role="admin"` → `201` nhưng role bị khóa `student`; trùng email hoa/khoảng trắng → `409`; email sai → `400`; MK ngắn → `400`. | **PASS** |
| **QA-03** | Hồi quy `6cc3e2a`: `/api/lessons` (`TC-10`) | `subject_id=x` → `400`; chỉ trả bài `published` (`['L1', 'L4']`), ẩn hoàn toàn `draft` & `archived`. | **PASS** |
| **QA-04** | Hồi quy `6cc3e2a`: Wildcard `%`/`_` & Multi-lesson (`TC-13, 14`) | `search=%25` khớp 1; `search=_test` khớp 1; `search=%25nope` trả 0; `lesson_id=L4` trả `200/1`. | **PASS** |
| **QA-05** | Hồi quy `6cc3e2a`: Bảo vệ `session['user_id']` sai kiểu (`TC-05`) | `session['user_id'] = 'not-a-number'` → `401`; `session['user_id'] = True` → `401`. | **PASS** |
| **QA-06** | Hồi quy `6cc3e2a`: Chặn câu hỏi chéo môn trong đề thi (`TC-29`) | Tạo đề thi môn `S1` với câu hỏi môn `S2` → `400 Bad Request`. | **PASS** |
| **QA-07** | Chính sách đề thi 0 câu hỏi (`TC-30` / `D-02`) | `POST /api/admin/assessments` với `question_ids: []` trả `201`. Ghi nhận `OBS-01`. | **INFO (`OBS-01`)** |
| **QA-08** | Chấm điểm có trọng số (`TC-41`, `F-WEIGHT`) | 4 câu trọng số `1, 2, 3, 4`; đúng Q1 & Q4 (`5/10`) → `score=50.0`, `is_passed=True`. | **PASS** |
| **QA-09** | Hồi quy `6cc3e2a`: Bảo toàn kết quả lịch sử khi ẩn câu hỏi (`TC-38`) | Sau `DELETE /api/admin/questions/<q1>`, `/quiz/results` vẫn trả `200` và hiển thị đủ `4` thẻ `review-q`. | **PASS** |
| **QA-10** | Chi tiết đề thi công khai không lộ đáp án (`TC-21`) | `GET /api/assessments/<id>` (anonymous) → `200`, không chứa khóa `questions`/đáp án/lời giải. | **PASS** |
| **QA-11** | Hồi quy `6cc3e2a`: `import_database_excel` lặp đảo đáp án đúng (`TC-51`) | Import 2 lần đảo `is_correct` từ option 1 → 2 thành công (`correct_option_ids=[2]`). | **PASS** |
| **QA-12** | Hồi quy `6cc3e2a`: Alembic `downgrade`/`upgrade` & `/health` (`TC-52, 53`) | `downgrade 20261116_01 → 20261115_01` và `upgrade → head` thành công; `/health` trả `200`. | **PASS** |
| **QA-13** | **Sprint 3 (Mới):** CSRF thật trên `POST /api/practice/start` (`TC-48`) | Thiếu `X-CSRF-Token` → `400`; có `X-CSRF-Token` → `201` tạo phiên luyện tập thích ứng thành công. | **PASS** |
| **QA-14** | **Sprint 3 (Mới):** Biên kẹp trình độ `[1.0, 10.0]` & Bảo vệ `LearningRule` (`TC-47, 49`) | `update_adaptive_level(9.8, 10.0, True) == 10.0`, `(1.2, 1.0, False) == 1.0`; chặn tiền tố nội bộ `__assessment_` (`400`) và chặn `target_material_id` khác môn (`400`). | **PASS** |
| **QA-15** | **Sprint 3 (Mới):** RBAC chặn `student` trên API Sprint 3 quản trị (`TC-49, 50`) | Học viên gọi `GET/POST /api/admin/learning-rules` và `GET /api/admin/analytics` đều bị từ chối `403 Forbidden`. | **PASS** |

### 3.2. Kiểm tra Cú pháp Python & JavaScript (19/19 PASS)
Nguồn log: [`evidence/syntax-check.log`](evidence/syntax-check.log)
- **Python (`python -m py_compile`):** **12/12** module biên dịch thành công (gồm `app/common/adaptive.py`, exit code `0`).
- **JavaScript (`node --check`):** **7/7** file hợp lệ (`admin.js`, `quiz.js`, `account.js`, `auth.js`, `library.js`, `main.js`, **`practice.js`**, exit code `0`).

---

## 4. Tổng hợp Kết quả theo 55 Ca Nghiệm thu (`TC-01..TC-55` — Sau Sprint 3)

| Phân hệ | Dải mã ca | Tổng số | Pass | Partial | Governance | Fail | Ghi chú (Commit `2d552da`) |
|---|---|---:|---:|---:|---:|---:|---|
| **F-01: Tài khoản & Phân quyền** | `TC-01..TC-08` | 8 | **8** | 0 | 0 | 0 | Đạt 100% (gồm CSRF thật & chống leo thang vai trò) |
| **F-02: Kho tài liệu & Đọc PDF** | `TC-09..TC-21` | 13 | **13** | 0 | 0 | 0 | Đạt 100% |
| **F-03: Quản trị nội dung & Liên kết** | `TC-22..TC-31` | 10 | **9** | **1** | 0 | 0 | `TC-30` (`Partial` — đề 0 câu chờ `D-02`) |
| **F-04/05: Thi, Chấm điểm & Lịch sử** | `TC-32..TC-45` | 14 | **14** | 0 | 0 | 0 | Đạt 100% (không thoái lui sau khi thêm Sprint 3) |
| **F-06/07/08: Thích ứng, Gợi ý & Thống kê (Sprint 3)** | `TC-46..TC-50` | 5 | **5** | **0** | **0** | 0 | **Đạt 100% (MỚI)** — Xác minh bởi `test_sprint3_features.py`, `QA-13..15`, ảnh `ui-practice.png`, `ui-results.png`, `ui-admin-analytics.png` |
| **EN-01..03 & Bản quyền nội dung** | `TC-51..TC-55` | 5 | **4** | 0 | **1** | 0 | `TC-51..54` đạt 100%; `TC-55` rà soát nguồn bản quyền học liệu thủ công |
| **TỔNG CỘNG** | **`TC-01..TC-55`** | **55** | **53** | **1** | **1** | **0** | **0 Fail · 100% tính năng phần mềm Sprint 1–3 đạt Pass** |
