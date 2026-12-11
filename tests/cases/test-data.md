# Đặc tả Dữ liệu Kiểm thử (Test Data Specification)

> **Ánh xạ Checklist:** Dòng **21 — Test data** (Mục 8: Test)  
> **Nguyên tắc cốt lõi:** **100% cô lập trên CSDL `exam_test`**, **0 dữ liệu định danh cá nhân (PII) thật**, **0 mật khẩu mặc định hard-code trong mã nguồn ứng dụng**, không dùng trực tiếp CSDL staging/production.

---

## 1. Bốn Nguồn Dữ liệu Kiểm thử Cô lập

| STT | Nguồn dữ liệu | Đường dẫn trong repo | Mục đích & Cách khởi tạo | Đảm bảo an toàn dữ liệu |
|---|---|---|---|---|
| **1** | **Bộ dữ liệu tổng hợp `seed_demo()`** | `app/seed/import_excel.py` (`seed_demo`, CLI `flask seed`) | Tạo dữ liệu mẫu nhất quán: 3 tài khoản (`admin@example.test`, `teacher@example.test`, `student@example.test`), 1 môn `DEMO-MATH`, 1 tài liệu `pdf/GTC1.pdf`, 3 câu hỏi độ khó `2 / 5.5 / 9` (mỗi câu 4 đáp án + lời giải), 2 đề thi (`Demo fixed quiz`, `Demo practice`). | Bắt buộc truyền mật khẩu ≥ 12 ký tự qua biến môi trường `DEMO_*_PASSWORD`; email dùng tên miền chuẩn RFC `.test`; chạy lặp idempotent. |
| **2** | **Fixtures cô lập tự động theo từng ca (`conftest.py`)** | `tests/conftest.py` (`application`, `app`, `demo`, `login_as`, `client`, `db`) | Chạy Alembic `upgrade` một lần theo session trên `exam_test`; trước mỗi hàm test thực hiện `TRUNCATE <13 tables> RESTART IDENTITY CASCADE` rồi tạo dữ liệu tối thiểu bằng `seed_demo()` với mật khẩu test-only (`test-<role>-password-123`). | Bảo vệ 5 lớp bởi `validate_test_database()` + kiểm tra sống `SELECT current_database() == 'exam_test'` + bắt buộc `ALLOW_TEST_DB_RESET=yes`. |
| **3** | **Bộ file Excel/CSV mẫu (`seed_data/` & Workbook động)** | `seed_data/tailieu.xlsx` (3 dòng), `quiz.xlsx` (12 câu), `users.xlsx` (3 dòng), `ScoreDatabase.xlsx` (84 dòng), `chatbot.xlsx` (4 dòng), `Data.csv` (145 dòng); `app/seed/import_database_excel.py` | Phục vụ kiểm thử `import_legacy()` (`flask import-excel`) và `import_database_excel()` (`flask import-db --clean`), cùng các workbook sinh động trong `tmp_path` bởi `openpyxl` để kiểm tra lỗi biên (độ khó `11`, plaintext password, xung đột dữ liệu, đảo `is_correct`). | `import_legacy()` mặc định bỏ qua `users.xlsx`, chỉ nhận `--include-users` khi mật khẩu đã là chuỗi hash hợp lệ (`scrypt:` / `pbkdf2:sha256:`), tuyệt đối từ chối plaintext. |
| **4** | **Fixture giả lập Lưu trữ PDF riêng tư (`stored`)** | `tests/test_material_storage.py` (`@pytest.fixture def stored`) | Cấu hình giả lập `SUPABASE_URL='https://example.supabase.co'`, `SUPABASE_SECRET_KEY='sb_secret_test_only'`, `SUPABASE_STORAGE_BUCKET='materials'` và bản ghi `Material(storage_bucket='materials', storage_path='GT1/notes.pdf')`, kết hợp `unittest.mock.Mock` cho `create_pdf_url` & `build_opener`. | Không gọi mạng thật, không cần khóa Supabase thật trong CI, kiểm soát chính xác mọi kịch bản lỗi mạng (`URLError`, `HTTPError 403`, URL giả mạo, thiếu cấu hình `503`). |

---

## 2. Danh mục 11 Fixture Chuẩn Nghiệm thu (`F-USER` .. `F-RULE`)

Đối chiếu chuẩn thiết kế nghiệm thu của Nhóm 18 cho 55 ca kiểm thử `TC-01..TC-55`:

| Mã Fixture | Dữ liệu yêu cầu | Trạng thái sử dụng (`6cc3e2a`) |
|---|---|---|
| **F-USER** | Trình duyệt ẩn danh, Học viên A (`student`), Học viên B (`otherstudent@example.test`), Giảng viên (`teacher`), Quản trị viên (`admin`) với mật khẩu test-only. | **Đã áp dụng** (`conftest.py`, `test_ac_2_5`, `QA-01..02`) |
| **F-SUBJECT** | 2 môn active (`S1`, `S2`) + 1 môn inactive; 2 bài `published` thuộc `S1` (`L1`, `L4`), 1 bài `draft` (`L2`), 1 bài `archived` (`L3`). | **Đã áp dụng** (`test_admin_and_exam.py`, `QA-03..04`) |
| **F-PDF** | Tài liệu active `M1` dùng Supabase private bucket/path; tài liệu `file_url='pdf/GTC1.pdf'` cũ; tài liệu inactive; tài liệu lỗi đường dẫn / thiếu file. | **Đã áp dụng** (`test_material_storage.py`) |
| **F-LINK** | `M1` liên kết đồng thời `L1` & `L4`; tài liệu không liên kết bài học; thao tác gán chéo môn (kỳ vọng từ chối `400`). | **Đã áp dụng** (`test_admin_and_exam.py`, `QA-04`) |
| **F-QUESTION** | 4 câu hỏi active môn `S1` (mỗi câu 4 đáp án không rỗng, đúng 1 đáp án đúng, có `topic` & `explanation`), 1 câu môn `S2`, 1 câu bị ẩn (`is_active=False`). | **Đã áp dụng** (`test_deva.py`, `QA-06`, `QA-08`, `QA-09`) |
| **F-QUIZ** | Đề thi cố định môn `S1` có `pass_score=50`, `duration_minutes=20`, trạng thái active & 1 đề inactive. | **Đã áp dụng** (`test_admin_and_exam.py`, `test_sprint_acceptance_criteria.py`) |
| **F-WEIGHT** | Đề thi có trọng số `Q1=1, Q2=2, Q3=3, Q4=4`. Trả lời đúng `Q1` & `Q4` đạt chính xác `5/10 = 50.0%` (`is_passed=True`). | **Đã áp dụng** (`QA-08`) |
| **F-TIME** | Phiên thi có `start_time` lùi về quá khứ vượt `duration_minutes` (+1 giây, +3 phút, +5 phút, +10 phút) để kiểm chứng cắt hạn trên server mà không phụ thuộc đồng hồ trình duyệt. | **Đã áp dụng** (`test_expired_attempt_auto_submits`, `test_ac_2_3`, `test_ac_2_4`) |
| **F-ANALYTICS** | Bộ 3 lượt thi (1 đạt 100%, 1 đạt 50% sai câu khó Grammar, 1 đang làm) cùng 3 câu hỏi (2 đã dùng, 1 chưa dùng) kiểm chứng chính xác `completion_rate=66.7%`, `avg=75.0`, phân bố 5 khoảng và `wrong_rate=50.0%`. | **Đã áp dụng (Sprint 3)** (`test_admin_analytics_metrics_distribution_hardest_items_and_rbac`, `ui-admin-analytics.png`) |
| **F-ADAPT** | Kho câu hỏi theo chủ đề có 3 mức độ (`3.0`, `5.0`, `7.0`) + 1 câu khác chủ đề, không lịch sử khởi đầu `5.0`, chuỗi đúng/sai điều chỉnh trình độ, kẹp biên `[1.0, 10.0]` và kịch bản cạn kho `pool_exhausted`. | **Đã áp dụng (Sprint 3)** (`test_adaptive_practice_level_adjustment_no_repeat_and_exhaustion`, `QA-14`, `ui-practice.png`) |
| **F-RULE** | Tập bản ghi `LearningRule` cho 3 kịch bản: bài yếu khớp rule + tài liệu/bài luyện (`recommendations_ready`), bài đúng 100% (`no_review_needed`), bài yếu môn trống học liệu (`no_matching_content`), kèm thử nghiệm chặn tiền tố nội bộ `__assessment_`. | **Đã áp dụng (Sprint 3)** (`test_result_analysis_learning_rules_reasons_edge_cases_and_privacy`, `QA-14`, `ui-results.png`) |

---

## 3. Lưu ý Vận hành Dữ liệu Kiểm thử

1. **Không sử dụng file backup hay DB staging**: Tuyệt đối không chạy `pytest` hoặc `flask import-db --clean` khi `DATABASE_URL` đang trỏ tới Render PostgreSQL (`exam_staging`).
2. **Làm sạch tự động**: Mọi bài test trong `tests/` đều tự `TRUNCATE` toàn bộ 13 bảng trên `exam_test` trước khi chạy và `rollback` sau khi kết thúc, đảm bảo không có trạng thái rò rỉ giữa các ca kiểm thử (zero test pollution).
3. **Tài khoản demo khi kiểm thử thủ công**: Đặt biến `DEMO_ADMIN_PASSWORD`, `DEMO_TEACHER_PASSWORD`, `DEMO_STUDENT_PASSWORD` (≥ 12 ký tự) trong `.env` cục bộ (đã nằm trong `.gitignore`), sau đó chạy `flask seed`.
