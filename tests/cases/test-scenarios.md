# Kịch bản Kiểm thử End-to-End (Test Scenarios)

> **Ánh xạ Checklist:** Dòng **20 — Test scenario** (Mục 8: Test)  
> **Commit kiểm chứng:** `2d552da` (Sprint 1–3)  
> **Kết quả:** **6/6 kịch bản E2E liên phân hệ đạt PASS (100%)**

---

## Tổng quan 6 Kịch bản E2E

| Mã kịch bản | Tên kịch bản | Phân hệ tham gia | Truy vết WBS / TC | Kết quả (`2d552da`) |
|---|---|---|---|---|
| **E2E-01** | Hành trình trọn vẹn học viên: Đăng ký → Đăng nhập → Tìm tài liệu & Đọc PDF → Làm bài thi → Xem kết quả & Lịch sử | Auth + Subjects + Library + PDF Storage + Exam + History | WBS 1.6, 1.7, 2.3–2.5 · TC-01, 04, 12, 15, 32, 40, 44, 45, 54 | **PASS** |
| **E2E-02** | Vòng đời nội dung Quản trị → Phản ánh tức thời tới Học viên & Bảo toàn dữ liệu lịch sử | Admin CRUD + Lessons + Materials + Questions + Library + Results | WBS 1.8, 1.9, 2.5 · TC-22, 24, 25, 28, 29, 31, 38, 54 | **PASS** |
| **E2E-03** | Độ tin cậy phiên thi: Auto-save → Reload khôi phục → Mất mạng đồng bộ lại → Hết giờ tự nộp & Nộp lặp Idempotent | Exam Engine + JS `quiz.js` + Server Clock + Grading + Admin Overview | WBS 2.1, 2.3, 2.4, 2.7 · TC-32, 33, 34, 36, 37, 39, 41, 43 | **PASS** |
| **E2E-04** | Bảo mật đa tầng: CSRF, RBAC 3 vai trò, Chống leo thang quyền, Cô lập phiên & Chống rò rỉ PDF/Static | Auth + CSRF + Decorators + Storage Signer + Static Route + Privacy | WBS 1.6, 1.8, 2.5 · TC-03, 05, 06, 07, 08, 16, 17, 18, 19, 21, 35 | **PASS** |
| **E2E-05** | Toàn vẹn dữ liệu & Vận hành: Seed lặp, Import Excel an toàn, Reset Sequence & Migration Downgrade/Upgrade | CLI Seed + Legacy/DB Excel Importer + PostgreSQL Constraints + Alembic | WBS 1.4, 1.5, 2.2 · TC-51, 52, 53 | **PASS** |
| **E2E-06** | **Vòng lặp Học tập Thích ứng Sprint 3:** Gắn tài liệu bổ trợ & `LearningRule` → Học viên thi cố định → Nhận gợi ý ôn tập theo chủ đề yếu → Luyện tập thích ứng tăng/giảm độ khó → Quản trị xem thống kê `/admin/analytics` | Admin Classification + LearningRule + Exam + Adaptive Engine (`/practice`) + Analytics (`/admin/analytics`) | WBS 3.1–3.5 · TC-46, 47, 48, 49, 50 | **PASS** |

---

## Chi tiết từng Kịch bản

### E2E-01: Hành trình trọn vẹn của học viên
- **Tiền điều kiện:** CSDL `exam_test` đã migrate `20261116_01` và chạy `seed_demo()` với môn học, bài học `published`, tài liệu PDF và đề thi 3 câu.
- **Các bước thực hiện:**
  1. Người dùng mới đăng ký tài khoản học viên (`POST /api/auth/register` kèm `study_type=auditory`, mật khẩu ≥ 6 ký tự).
  2. Lấy CSRF token (`GET /api/csrf`) và đăng nhập (`POST /api/auth/login`) → nhận `redirect_url = "/account"`.
  3. Tại `/account`, tải danh sách môn học (`/api/subjects`), bài học xuất bản (`/api/lessons`), tìm kiếm tài liệu bằng từ khóa không dấu & lọc theo `lesson_id` (`/api/materials`).
  4. Mở trang đọc tài liệu (`/reading?id=<mid>`) và kiểm tra chuyển hướng đọc PDF qua `/api/materials/<mid>/file` với header `Cache-Control: private, no-store`.
  5. Mở đề thi (`/quiz?id=<aid>`), hệ thống tạo phiên làm bài `in_progress`, chọn và lưu đáp án từng câu (`POST /api/attempts/<att_id>/answers`).
  6. Nộp bài (`POST /api/attempts/<att_id>/submit`), kiểm tra chấm điểm phía server và chuyển tới `/quiz/results?attempt_id=<att_id>` xem điểm, tỷ lệ đúng/sai, số câu bỏ trống, thời gian làm và lời giải.
  7. Truy cập `/history`, kiểm tra `/api/attempts` và `/api/attempts/summary` hiển thị chính xác lượt vừa hoàn thành.
- **Bằng chứng xác minh:** `test_ac_1_6`, `test_ac_1_7`, `test_reader_uses_authorized_endpoint`, `test_exam_autosave_resume_submit_and_history`, `QA-01`, ảnh `ui-login.png` → `ui-account.png` → `ui-quiz.png` → `ui-results.png` → `ui-history.png`.
- **Kết quả:** **PASS**.

---

### E2E-02: Vòng đời nội dung Quản trị → Phản ánh tức thời tới Học viên
- **Tiền điều kiện:** Có sẵn tài khoản `admin`, `teacher`, `student` và ít nhất 1 môn học.
- **Các bước thực hiện:**
  1. `admin` đăng nhập (`/admin`), tạo môn học mới (`POST /api/admin/subjects`), bài học mới (`POST /api/admin/lessons`), tài liệu mới gắn `lesson_ids` (`POST /api/admin/materials`).
  2. `student` tìm kiếm tài liệu mới ngay lập tức trên `/api/materials` và mở `/reading?id=<mid>` thành công (`200`).
  3. `admin` cập nhật tiêu đề tài liệu (`PUT /api/admin/materials/<mid>`) và cập nhật nội dung/đáp án đúng của câu hỏi đã từng được thi (`PUT /api/admin/questions/<qid>`) → `student` thấy ngay tiêu đề mới, khóa ngoại `AttemptAnswer` vẫn toàn vẹn.
  4. `admin` thử tạo đề thi gắn câu hỏi khác môn → hệ thống từ chối `400`. Tạo đề hợp lệ với trọng số `points` thành công.
  5. Học viên hoàn thành bài thi, sau đó `admin` ẩn mềm câu hỏi (`DELETE /api/admin/questions/<qid>`) và ẩn tài liệu/môn học (`PATCH toggle-status`).
  6. Xác minh: danh mục học viên ẩn ngay tài liệu & đề thi thuộc môn đã tắt (`404` khi mở file); bài học có liên kết khi xóa tự chuyển `archived`; trang kết quả bài cũ của học viên vẫn hiển thị đủ các câu đã thi (`review_cards = 4`).
- **Bằng chứng xác minh:** `test_admin_subject_and_lesson_crud`, `test_admin_material_lesson_link_and_toggle`, `test_admin_question_inplace_option_update_with_attempt_answer`, `test_ac_1_9`, `QA-06`, `QA-09`, ảnh `ui-admin.png`.
- **Kết quả:** **PASS**.

---

### E2E-03: Độ tin cậy phiên thi (Auto-save, Reload, Offline, Timeout & Idempotency)
- **Tiền điều kiện:** Học viên đăng nhập và bắt đầu 1 đề thi có thời lượng `duration_minutes` cố định.
- **Các bước thực hiện:**
  1. Mở `GET /quiz?id=<aid>` → sinh duy nhất 1 bản ghi `Attempt` (`in_progress`) với `start_time` UTC.
  2. Auto-save câu 1 và câu 2 → tải lại trang `GET /quiz?id=<aid>` → xác minh không tạo bản ghi `Attempt` thứ 2, giữ nguyên đáp án đã chọn và thời gian còn lại.
  3. Mô phỏng mất kết nối mạng: kiểm tra DOM có `#offline-banner`, lưu tạm `localStorage`, sau đó gọi đồng bộ hàng loạt (`answers: [Q1, Q2, Q3]`) → `saved_count = 3`.
  4. Nộp bài 2 lần liên tiếp (`POST /api/attempts/<id>/submit`) → lần 2 trả nguyên điểm cũ, tổng số bản ghi `Attempt` không tăng; thử lưu lại đáp án sau khi đã nộp → bị chặn `409 Conflict`.
  5. Kiểm tra hết giờ: (a) quá hạn 1 giây gửi đáp án mới bị từ chối lưu và tự nộp (`expired: true`); (b) đóng tab quá hạn, sau đó `admin` gọi `/api/admin/overview` tự động chốt `status = 'completed'`; (c) payload đáp án gửi trễ kèm `/submit` bị server bỏ qua.
  6. Kiểm tra chấm điểm có trọng số (`Q1=1, Q2=2, Q3=3, Q4=4`, đúng Q1 & Q4 → `50.0%`, `is_passed=True`).
- **Bằng chứng xác minh:** `test_exam_autosave_resume_submit_and_history`, `test_expired_attempt_auto_submits`, `test_ac_2_1`, `test_ac_2_3`, `test_ac_2_4`, `test_ac_2_7`, `QA-08`.
- **Kết quả:** **PASS**.

---

### E2E-04: Bảo mật đa tầng, Phân quyền RBAC & Cô lập riêng tư
- **Tiền điều kiện:** Hệ thống bật đầy đủ CSRF (`WTF_CSRF_ENABLED=True`), có tài khoản `student A`, `student B`, `teacher`, `admin` và tài liệu private Supabase.
- **Các bước thực hiện:**
  1. Gửi `POST /api/auth/register` kèm `role="admin"` → hệ thống cưỡng bức vai trò `student`.
  2. Gửi `POST /api/auth/login` thiếu `X-CSRF-Token` → `400`; có token hợp lệ → `200`; sau `logout` phiên cũ bị vô hiệu hóa (`401`).
  3. Giả mạo cookie `session['role'] = 'admin'`, `session['user_id'] = 'abc'`, `session['user_id'] = True`, `session['user_id'] = 999999` → đều bị từ chối an toàn (`403`/`401`), không xảy ra lỗi `500`.
  4. `student` gọi các endpoint `/api/admin/*` → `403`; `teacher` gọi `PATCH /api/admin/users/<id>/role` → `403`; `admin` tự hạ quyền chính mình → `400`.
  5. `student B` thử lưu/nộp hộ vào `attempt_id` của `student A` và xem `/quiz/results?attempt_id=<A>` → `404`; `student A` xem kết quả khi bài đang `in_progress` → `302` quay về `/quiz`.
  6. Anonymous gọi `/api/materials/<id>/file` → `401` (không ký URL); thử 7 payload đường dẫn xấu vào Admin Material → `400`; lỗi upstream Supabase trả `502` không lộ khóa; path traversal `/static/pdf/../../config.py` → `404`.
- **Bằng chứng xác minh:** `test_role_permissions`, `test_anonymous_and_forged_role`, `test_material_storage.py` (34 ca), `test_ac_2_5`, `QA-01`, `QA-02`, `QA-05`, `QA-10`.
- **Kết quả:** **PASS**.

---

### E2E-05: Toàn vẹn Dữ liệu, Import Excel & Migration Downgrade/Upgrade
- **Tiền điều kiện:** CSDL `exam_test` sạch, bật `ALLOW_TEST_DB_RESET=yes`.
- **Các bước thực hiện:**
  1. Xác minh cơ chế `validate_test_database()` chặn reset nhầm DB dev hoặc SQLite hoặc thiếu `ALLOW_TEST_DB_RESET=yes`.
  2. Chạy `flask seed` khi thiếu `DEMO_*_PASSWORD` → thất bại có kiểm soát; khi đủ mật khẩu ≥ 12 ký tự chạy lặp 2 lần → idempotent.
  3. Chạy `import_legacy()` với workbook hợp lệ 2 lần → không trùng; chèn `difficulty=11` hoặc mật khẩu plaintext → rollback toàn bộ transaction; chèn explicit `id=100` rồi `reset_sequences()` → ID kế tiếp `> 100`.
  4. Chạy `import_database_excel()` 2 lần liên tiếp có đảo đáp án đúng (`is_correct`) giữa các option → thành công không vi phạm `uq_question_options_one_correct`.
  5. Chạy Alembic `downgrade('20261115_01')` rồi `upgrade('head')` (`20261116_01`) → thành công sạch, xác minh đủ 13 bảng & 2 extension PostgreSQL (`unaccent`, `pg_trgm`).
- **Bằng chứng xác minh:** `test_deva.py` (15 ca tích hợp), `QA-11`, `QA-12`.
- **Kết quả:** **PASS**.

---

### E2E-06: Vòng lặp Học tập Thích ứng & Thống kê Nâng cao (Sprint 3)
- **Tiền điều kiện:** CSDL `exam_test` có môn học, bài học, tài liệu PDF, ngân hàng câu hỏi nhiều mức độ (`3.0`, `5.0`, `7.0`) theo chủ đề và đề thi cố định.
- **Các bước thực hiện:**
  1. Giảng viên phân loại đề thi với `topic`, `lesson_ids`, `material_ids` (`POST/PUT /api/admin/assessments`) và thiết lập quy tắc ôn tập (`POST /api/admin/learning-rules`).
  2. Học viên kiểm tra tài nguyên đề thi (`GET /api/assessments/<id>/resources`), làm và nộp bài thi cố định có câu sai ở chủ đề yếu.
  3. Tại `/quiz/results` & `GET /api/attempts/<id>/recommendations`, hệ thống kích hoạt `LearningRule`, trả về tài liệu ôn tập, đề luyện tập phù hợp kèm lý do rõ và nút chuyển thẳng sang `/practice`.
  4. Học viên vào `/practice`, xem trình độ ước lượng (`/api/practice/profile`), bắt đầu phiên thích ứng (`POST /api/practice/start` có CSRF) → trả lời đúng (tăng trình độ, lên câu khó hơn `7.0`) → trả lời sai (giảm trình độ, chọn câu `3.0`) → hết câu phù hợp kết thúc sạch `pool_exhausted`, không lặp câu; thi lại đề cố định vẫn hoạt động bình thường.
  5. Quản trị viên mở `/admin/analytics` & `GET /api/admin/analytics`, đối chiếu chính xác `started_attempts`, `completed_attempts`, `completion_rate`, `score_distribution`, mức sử dụng ngân hàng câu hỏi và bảng câu hỏi/chủ đề có tỷ lệ sai cao nhất (trong khi học viên truy cập bị chặn `403`/`302`).
- **Bằng chứng xác minh:** `tests/test_sprint3_features.py` (4/4), `QA-13`, `QA-14`, `QA-15`, ảnh `ui-practice.png`, `ui-results.png`, `ui-admin-analytics.png`.
- **Kết quả:** **PASS**.
