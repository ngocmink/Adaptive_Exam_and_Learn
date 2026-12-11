# Danh mục Kiểm thử Hồi quy (Regression Checklist — Sprint 1–3)

> **Ánh xạ Checklist:** Dòng **26 — Regression checklist** (Mục 9: Báo cáo kiểm thử)  
> **Phiên bản áp dụng:** Commit `2d552da` (Hoàn thiện Sprint 1 + Sprint 2 + Sprint 3 · Release Gate nghiệm thu cuối kỳ)  
> **Nguyên tắc:** Trước mỗi lần merge Pull Request vào `main` hoặc trước mốc bảo vệ/bàn giao, toàn bộ 8 nhóm hạng mục hồi quy dưới đây phải được xác nhận đạt và không có tính năng cũ nào thoái lui.

---

## 1. Cổng Tự động Hóa (Automated CI & Pytest Gate)

- [x] **CI-01:** `python -m py_compile` vượt qua cho toàn bộ **12 module Python** cốt lõi (bao gồm `app/common/adaptive.py`). *(Xác minh: `syntax-check.log`)*
- [x] **CI-02:** `node --check` vượt qua cho toàn bộ **7 file JavaScript** (`admin.js`, `quiz.js`, `account.js`, `auth.js`, `library.js`, `main.js`, **`practice.js`**). *(Xác minh: `syntax-check.log`)*
- [x] **CI-03:** Bộ `pytest -v` trên PostgreSQL 16 cô lập (`exam_test`, `ALLOW_TEST_DB_RESET=yes`) đạt **100/100 PASSED (0 Failed, 0 Skipped)** trên cả 5 file test. *(Xác minh: `pytest-full-run.log`)*
- [x] **CI-04:** Cơ chế bảo vệ `validate_test_database()` chặn thành công mọi nỗ lực trỏ `TEST_DATABASE_URL` trùng DB dev, dùng SQLite hoặc thiếu `ALLOW_TEST_DB_RESET=yes`.

---

## 2. Hồi quy Phân hệ Xác thực, CSRF & Phân quyền RBAC (F-01)

- [x] **REG-AUTH-01:** Đăng ký tài khoản mới hỗ trợ đủ 4 `study_type` (`visual`, `auditory`, `reading`, `kinesthetic`), chuẩn hóa email thường/trim, hash mật khẩu, không lộ `password_hash`.
- [x] **REG-AUTH-02:** Từ chối trùng email không phân biệt hoa/thường (`409`), email sai định dạng (`400`), mật khẩu < 6 ký tự (`400`), và ép vai trò `student` dù payload gửi `role="admin"`. *(Xác minh: `QA-02`)*
- [x] **REG-AUTH-03:** Bảo vệ CSRF thật (`WTF_CSRF_ENABLED=True`) từ chối POST thiếu `X-CSRF-Token` (`400`) và chấp nhận token từ `GET /api/csrf` trên cả Auth (`/login`, `/logout`) và Sprint 3 (`/api/practice/start`). *(Xác minh: `QA-01`, `QA-13`)*
- [x] **REG-AUTH-04:** Đăng nhập chuyển hướng đúng vai trò (`student → /account`, `teacher/admin → /admin`); đăng xuất xóa phiên (`/api/auth/me → 401`).
- [x] **REG-AUTH-05:** Không tin cậy `session['role']`; giả mạo role nhận `403`; giả mạo `session['user_id']` dạng chuỗi/boolean/ID không tồn tại nhận `401` an toàn *(hồi quy `BUG-003`)*. *(Xác minh: `QA-05`)*
- [x] **REG-AUTH-06:** Anonymous truy cập `/api/admin/*` nhận `401`, `/admin` & `/admin/analytics` chuyển hướng `302 /login`; `student` nhận `403` cho toàn bộ API quản trị (gồm `/api/admin/learning-rules` & `/api/admin/analytics`) và `302 /account` cho trang quản trị; chỉ `admin` đổi được vai trò user (`teacher → 403`, tự đổi → `400`). *(Xác minh: `QA-15`)*

---

## 3. Hồi quy Kho Tài liệu, Bài học & Đọc PDF Bảo mật (F-02)

- [x] **REG-LIB-01:** `GET /api/subjects` chỉ trả môn active với `material_count`, `assessment_count` không bị nhân bản.
- [x] **REG-LIB-02:** `GET /api/lessons` từ chối `subject_id` không hợp lệ (`400`) và chỉ trả bài học `published`, không lộ `draft`/`archived` *(hồi quy `BUG-001`)*. *(Xác minh: `QA-03`)*
- [x] **REG-LIB-03:** Tìm kiếm tiếng Việt không dấu (`unaccent`) hoạt động chính xác; ký tự `%`, `_` được thoát literal trên cả `/api/materials` & `/api/assessments` *(hồi quy `BUG-002`)*. *(Xác minh: `QA-04`)*
- [x] **REG-LIB-04:** Tài liệu gắn nhiều bài học lọc theo `lesson_id` trả `200`, không lặp bản ghi và không lỗi SQL duplicate alias. *(Xác minh: `QA-04`)*
- [x] **REG-LIB-05:** `GET /api/materials/<id>/file` từ chối anonymous (`401`, không ký URL), từ chối tài liệu/môn học inactive (`404`, không ký URL), đặt `Cache-Control: private, no-store` & `Referrer-Policy: no-referrer`, ký URL hạn 1 giờ (`expiresIn=3600`).
- [x] **REG-LIB-06:** Tương thích ngược tài liệu cũ `pdf/GTC1.pdf`; chặn path traversal `/static/pdf/../../config.py` (`404`); lỗi upstream Supabase trả `502`/`503` không rò rỉ khóa `sb_secret_`.

---

## 4. Hồi quy Quản trị Nội dung CRUD & Phân loại Đề thi (F-03, WBS 3.3)

- [x] **REG-ADM-01:** CRUD Môn học (chặn trùng `code` `409`, toggle active ẩn đồng bộ tài liệu & đề thi phía học viên).
- [x] **REG-ADM-02:** CRUD Bài học: xóa cứng bài chưa liên kết, tự động chuyển `archived` cho bài đang có liên kết tài liệu/câu hỏi.
- [x] **REG-ADM-03:** CRUD Tài liệu: gắn & thay thế nguồn `storage_path` ↔ `file_url` sạch sẽ, từ chối 7 dạng nguồn xấu (`400`), gán `lesson_ids` cùng môn.
- [x] **REG-ADM-04:** CRUD Câu hỏi: bắt buộc 4 đáp án không rỗng & đúng 1 đáp án đúng, độ khó `[1, 10]`; cập nhật in-place giữ nguyên `QuestionOption.id` không vỡ FK `AttemptAnswer`.
- [x] **REG-ADM-05:** CRUD Đề thi: chặn câu hỏi khác môn (`400`, *hồi quy `BUG-004`*), lưu đúng thứ tự & trọng số `points`, gắn/cập nhật `topic`, `lesson_ids`, `material_ids` (WBS 3.3); public detail không lộ đáp án; `/api/assessments/<id>/resources` yêu cầu đăng nhập (`401` cho anonymous) và ẩn tức thời tài liệu/bài học inactive hoặc `archived`. *(Xác minh: `test_sprint3_features.py`, `QA-06`, `QA-10`)*

---

## 5. Hồi quy Luồng Thi Cố định, Chấm điểm & Lịch sử (F-04, F-05)

- [x] **REG-EXAM-01:** Mở `/quiz?id=<id>` sinh duy nhất 1 `Attempt` (`in_progress`); auto-save từng câu & tải lại trang khôi phục đúng `attempt.id`, đáp án và đồng hồ còn lại.
- [x] **REG-EXAM-02:** Sở hữu phiên thi nghiêm ngặt: người dùng khác lưu/nộp hộ → `404`; xem kết quả của học viên khác → `404`; xem kết quả khi bài đang làm → `302` quay về `/quiz`.
- [x] **REG-EXAM-03:** Đồng bộ hàng loạt sau khi mất mạng (`answers: [...]`), hiển thị đủ trạng thái UX (`autosave-status`, `offline-banner`, `submit-modal`, `timeout-overlay`).
- [x] **REG-EXAM-04:** Chấm điểm hoàn toàn phía server, hỗ trợ trọng số `points` chính xác 1 chữ số thập phân (`50.0%`), nộp lặp idempotent, khóa sửa sau nộp (`409`). *(Xác minh: `QA-08`)*
- [x] **REG-EXAM-05:** Cắt hạn nghiêm ngặt theo đồng hồ server: quá hạn 1 giây từ chối lưu đáp án mới & tự nộp; đóng tab quá hạn được tự động chốt trong `overview()` & `analytics()`; bỏ qua đáp án gửi trễ.
- [x] **REG-EXAM-06:** Ẩn mềm câu hỏi sau khi học viên đã nộp bài không làm mất câu hỏi trên trang xem lại kết quả `/quiz/results` *(hồi quy `BUG-005`)*. *(Xác minh: `QA-09`)*
- [x] **REG-EXAM-07:** Chế độ thi cố định (`/quiz`) và danh mục `/api/assessments` **không bị ảnh hưởng** bởi container nội bộ `__ADAPTIVE_ENGINE__` của Sprint 3. *(Xác minh: `test_adaptive_practice_level_adjustment_no_repeat_and_exhaustion`)*

---

## 6. Hồi quy CSDL, Migration & Nạp Dữ liệu (EN-01, EN-02)

- [x] **REG-DB-01:** Schema giữ nguyên **13 bảng chuẩn ERD** (Sprint 3 không phá vỡ schema) + 2 extension `unaccent`, `pg_trgm`; toàn bộ ràng buộc PostgreSQL (`uq_question_options_one_correct`, composite FK `attempt_answers`, `ck_materials_*`) hoạt động đúng.
- [x] **REG-DB-02:** `flask db downgrade 20261115_01` và `flask db upgrade head` chạy sạch không lỗi tên constraint *(hồi quy `BUG-006`)*. *(Xác minh: `QA-12`)*
- [x] **REG-DB-03:** `flask seed` yêu cầu `DEMO_*_PASSWORD` ≥ 12 ký tự và chạy lặp idempotent; `import_legacy()` rollback nguyên tử khi lỗi; `import_database_excel()` chạy lặp đổi đáp án đúng không lỗi unique index *(hồi quy `BUG-006`)*. *(Xác minh: `QA-11`)*
- [x] **REG-DB-04:** Không lưu `.env`, khóa bí mật Supabase hay file backup DB trong Git; `GET /health` trả `200`.

---

## 7. Hồi quy Luyện tập Thích ứng & Gợi ý Ôn tập (F-06, F-07 — Sprint 3)

- [x] **REG-S3-01 (`US-21`, `US-22` — WBS 3.1, 3.2):** `GET /practice` & `/api/practice/profile` ước lượng đúng trình độ khởi đầu `5.0` và cập nhật theo lịch sử; `update_adaptive_level` kẹp biên chặt trong `[1.0, 10.0]` (`QA-14`); chọn câu đúng chủ đề/độ khó gần nhất, tăng độ khó khi đúng & giảm khi sai, **không lặp câu** trong cùng phiên, tự kết thúc sạch khi cạn kho (`pool_exhausted`) và hỗ trợ kết thúc sớm (`/finish`). *(Xác minh: `test_sprint3_features.py`, `ui-practice.png`)*
- [x] **REG-S3-02 (`US-22` Ownership & CSRF):** Học viên khác gọi `/api/practice/<id>/finish` hoặc `/answer` bị chặn `404`; `POST /api/practice/start` được bảo vệ bởi CSRF (`400` khi thiếu token, `201` khi có token). *(Xác minh: `QA-13`, `test_sprint3_features.py`)*
- [x] **REG-S3-03 (`US-23` — WBS 3.4):** CRUD `LearningRule` (`/api/admin/learning-rules`) chặn tiền tố nội bộ `__assessment_` (`400`) và chặn gắn tài liệu khác môn (`400`); phân tích bài yếu kích hoạt đúng quy tắc kèm lý do, gợi ý tài liệu & bài luyện; bài đúng 100% trả `no_review_needed`; môn thiếu học liệu trả `no_matching_content`; học viên khác gọi `/api/attempts/<id>/recommendations` bị chặn `404`. *(Xác minh: `test_sprint3_features.py`, `QA-14`, `ui-results.png`)*

---

## 8. Hồi quy Thống kê Quản trị Nâng cao (F-08 — Sprint 3, WBS 3.5)

- [x] **REG-S3-04 (`US-24` Analytics & RBAC):** `GET /admin/analytics` & `GET /api/admin/analytics` chặn anonymous (`401`/`302`) và `student` (`403`/`302`); tính chính xác `started_attempts`, `completed_attempts`, `in_progress_attempts`, `completion_rate`, `average_score`, `pass_rate`, 5 khoảng `score_distribution`, sử dụng ngân hàng câu hỏi (`total`, `used_in_assessments`, `answered`, `unused`) và bảng xếp hạng `hardest_questions` / `hardest_topics` kèm `answer_count` & `wrong_rate`. *(Xác minh: `test_sprint3_features.py`, `QA-15`, `ui-admin-analytics.png`)*
- [ ] **REG-OPT-01 (Cải tiến hậu nghiệm thu — `OBS-01..05`):** Bổ sung `app/common/adaptive.py` & `js/practice.js` vào `.github/workflows/ci.yml`, chốt chính sách `D-02` (đề thi 0 câu), kiểm tra `Subject` tồn tại trong `update_learning_rule` và hoàn thiện sổ rà soát bản quyền học liệu `TC-55`.
