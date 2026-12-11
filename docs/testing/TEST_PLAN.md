# Kế hoạch Kiểm thử (Test Plan) — Hệ thống Học tập & Khảo thí Thích ứng (VISE)

- **Mã học phần / Nhóm**: `172880` — Nhóm 18
- **Dự án**: Adaptive Exam and Learn (`VISE`)
- **Repository**: `https://github.com/ngocmink/Adaptive_Exam_and_Learn`
- **Phạm vi**: Sprint 1 (Foundation), Sprint 2 (Core Exam Flow), Sprint 3 (Adaptive Practice, Recommendations & Analytics)

---

## 1. Mục tiêu Kiểm thử (Test Objectives)

1. Đảm bảo toàn bộ **8 nhóm chức năng (`F-01..F-08`)**, **25 User Stories (`US-01..US-25`)** và các tiêu chí nghiệm thu (Acceptance Criteria) của 3 Sprint hoạt động chính xác.
2. Đảm bảo phân quyền chặt chẽ (**RBAC**) giữa 4 tác nhân: `Anonymous` (chưa đăng nhập), `Student` (học viên), `Teacher` (giảng viên) và `Admin` (quản trị viên).
3. Đảm bảo toàn vẹn dữ liệu trên lược đồ **13 bảng PostgreSQL** (`users`, `subjects`, `lessons`, `materials`, `lesson_materials`, `questions`, `question_options`, `question_lessons`, `assessments`, `assessment_questions`, `attempts`, `attempt_answers`, `learning_rules`).
4. Xác minh tính đúng đắn của các luồng nghiệp vụ trọng yếu:
   - Làm bài thi có bấm giờ, tự động lưu đáp án (autosave), khôi phục khi tải lại trang/mất mạng tạm thời, tự thu bài khi hết giờ và khóa sửa đổi sau khi nộp.
   - Chế độ **Luyện tập thích ứng (Adaptive Practice)**: ước lượng trình độ `1.0–10.0`, điều chỉnh độ khó sau từng câu, không lặp câu trong cùng phiên, xử lý cạn kho câu hỏi mà không ảnh hưởng đề thi cố định.
   - Phân tích kết quả theo `LearningRule`, gợi ý tài liệu/bài luyện tập kèm lý do và bảo mật quyền riêng tư kết quả của từng học viên.
   - Thống kê học tập và tình hình sử dụng ngân hàng câu hỏi cho quản trị viên/giảng viên.

---

## 2. Phạm vi Kiểm thử (Test Scope)

### 2.1. Trong phạm vi (In-Scope)
| Phân hệ | Nội dung kiểm thử | Sprint |
| --- | --- | --- |
| Xác thực & Phiên (`app/auth/`) | Đăng ký, đăng nhập, đăng xuất, chuẩn hóa email, băm mật khẩu Werkzeug, điều hướng theo vai trò, CSRF | Sprint 1 |
| Thư viện học tập & PDF (`app/library/`, `app/common/material_storage.py`) | Tìm kiếm không dấu (`unaccent`), lọc môn/bài học/độ khó, phân trang, ký URL đọc PDF qua Supabase Storage & chặn path traversal | Sprint 1 |
| Quản trị nội dung (`app/admin/`) | CRUD Môn học, Bài học, Tài liệu, Ngân hàng câu hỏi (4 đáp án, 1 đáp án đúng, LaTeX), Đề thi & Quản lý vai trò người dùng | Sprint 1–2 |
| Thi trực tuyến & Chấm điểm (`app/library/routes.py`, `js/quiz.js`) | Bắt đầu lượt thi, đồng hồ đếm ngược, autosave từng câu & batch resync, tự nộp khi hết giờ, chấm điểm phía server (idempotent), xem lại lời giải & lịch sử | Sprint 2 |
| Luyện tập thích ứng (`app/common/adaptive.py`, `js/practice.js`) | Hồ sơ năng lực, chọn câu hỏi gần trình độ theo môn/bài/chủ đề, tăng/giảm level, không lặp câu, xử lý hết câu & kết thúc sớm | Sprint 3 |
| Phân loại đề, Gợi ý ôn tập & Thống kê (`/admin/analytics`) | Gắn chủ đề/bài học/tài liệu bổ trợ cho đề thi; CRUD `LearningRule` & gợi ý cá nhân hóa (`no_review_needed`, `no_matching_content`); Dashboard & API thống kê | Sprint 3 |

### 2.2. Ngoài phạm vi (Out-of-Scope)
- Kiểm thử chịu tải quy mô lớn (Stress/Load Testing hàng nghìn người dùng đồng thời).
- Chấm thi tự luận bằng AI/NLP (hệ thống hiện tập trung vào trắc nghiệm khách quan 4 lựa chọn).

---

## 3. Chiến lược & Các cấp độ Kiểm thử (Test Strategy & Levels)

Hệ thống kết hợp **100 ca kiểm thử tự động (`pytest`)** trong thư mục `tests/` (chạy tự động qua GitHub Actions `.github/workflows/ci.yml`) với **20 ca kiểm thử giao diện đặc tả thủ công (`UI-01..UI-20`)** và **5 kịch bản End-to-End (`E2E-01..E2E-05`)**:

1. **Functional Test (58 ca tự động)**: Kiểm thử đơn vị nghiệp vụ, API endpoints, validation dữ liệu đầu vào, tìm kiếm bỏ dấu tiếng Việt, bộ lọc/phân trang, chấm điểm, thuật toán thích ứng và ma trận phân quyền RBAC.
2. **UI Test (24 ca = 4 ca tự động + 20 ca đặc tả giao diện)**: Kiểm thử khả năng truy cập route giao diện, render HTML/Jinja2, các trạng thái UX (loading/empty/error/autosave indicator/modal xác nhận nộp bài/biểu đồ Chart.js/công thức MathJax) trên 8 màn hình chính.
3. **Integration Test (38 ca tự động)**: Kiểm thử tích hợp nhiều lớp giữa Flask Blueprint ↔ SQLAlchemy ORM ↔ Ràng buộc toàn vẹn CSDL PostgreSQL (`CheckConstraint`, `UniqueConstraint`, `ForeignKeyConstraint`), CLI nạp dữ liệu Excel (`seed_demo`, `import_database_excel`), bộ ký URL Supabase Storage và luồng trạng thái bài thi xuyên suốt.
4. **End-to-End Test Scenarios (5 kịch bản)**: Kiểm thử luồng nghiệp vụ hoàn chỉnh liên phân hệ từ góc nhìn Admin/Giảng viên cấu hình nội dung đến Học viên học tập, thi cử và nhận gợi ý ôn tập.

---

## 4. Ma trận Phân quyền Kiểm thử (RBAC Test Matrix)

| Nhóm Tài nguyên / Route | Anonymous | Student | Teacher | Admin |
| --- | --- | --- | --- | --- |
| `POST /api/auth/register`, `POST /api/auth/login` | `200 / 201` | `200 / 201` | `200 / 201` | `200 / 201` |
| `GET /api/subjects`, `GET /api/materials`, `GET /api/assessments` (chỉ nội dung `is_active=True`) | `200` | `200` | `200` | `200` |
| `GET /reading`, `GET /api/materials/<id>/file`, `GET /api/assessments/<id>/resources` | `302 / 401` | `200` | `200` | `200` |
| `GET /quiz`, `GET /practice`, `POST /api/attempts/*`, `POST /api/practice/*` | `302 / 401` | `200 / 201` (chính chủ) | `200 / 201` | `200 / 201` |
| `GET /quiz/results?attempt_id=X`, `GET /api/attempts/X/recommendations` của học viên khác | `302 / 401` | `404` (chặn xem bài người khác) | `200` | `200` |
| `GET /admin`, `GET /admin/analytics`, CRUD `/api/admin/*` (môn/bài/tài liệu/câu hỏi/đề/quy tắc) | `302 / 401` | `302 / 403` | `200 / 201` | `200 / 201` |
| `PATCH /api/admin/users/<id>/role` (thay đổi vai trò tài khoản) | `401` | `403` | `403` | `200` |

---

## 5. Môi trường & Công cụ Kiểm thử (Test Environment & Tools)

- **Ngôn ngữ & Framework**: Python 3.11+, Flask 3.x, SQLAlchemy 2.x, Flask-Migrate (Alembic), Pytest.
- **Cơ sở dữ liệu kiểm thử**:
  - **CI & Chuẩn Production**: PostgreSQL 16 (database cô lập bắt buộc tên `exam_test`, bảo vệ bởi chốt chặn `validate_test_database()` và biến môi trường `ALLOW_TEST_DB_RESET=yes` trong `tests/conftest.py` để tuyệt đối không ghi đè DB dev/staging).
  - **Kiểm thử nhanh cô lập**: In-memory SQLite hỗ trợ hàm `unaccent` giả lập phục vụ chạy kiểm thử hồi quy cục bộ khi không bật Docker.
- **CI/CD**: GitHub Actions (`.github/workflows/ci.yml`) tự động khởi tạo container PostgreSQL `exam_test`, áp dụng `flask db upgrade` và chạy toàn bộ `pytest`.
- **Cách chạy kiểm thử**:
  ```bash
  # Trên môi trường có PostgreSQL test (Docker port 55433 hoặc CI)
  ALLOW_TEST_DB_RESET=yes pytest -v

  # Kiểm tra tổng số lượng ca kiểm thử tự động (100 ca)
  pytest --collect-only -q
  ```

---

## 6. Tiêu chí Bắt đầu / Kết thúc & Quản lý Rủi ro

### 6.1. Tiêu chí Bắt đầu & Kết thúc (Entry & Exit Criteria)
- **Entry Criteria**: Lược đồ CSDL khởi tạo thành công đủ 13 bảng; ứng dụng Flask khởi chạy không lỗi cú pháp Python/JS; dữ liệu seed mẫu nạp thành công không vi phạm ràng buộc khóa ngoại.
- **Exit Criteria**:
  - **100% (100/100)** ca kiểm thử tự động `pytest` đạt `PASS`, không có lỗi nghiêm trọng (Critical/High) tồn đọng.
  - **100% (20/20)** ca kiểm thử UI đặc tả và **5/5** kịch bản End-to-End đạt kết quả mong đợi.
  - Không làm rò rỉ đáp án đúng (`is_correct`) ở các API công khai trước khi học viên nộp bài.

### 6.2. Rủi ro & Biện pháp Giảm thiểu (Risks & Mitigations)
| Rủi ro | Mức độ | Biện pháp kiểm soát trong kiểm thử |
| --- | --- | --- |
| Reset nhầm CSDL phát triển/staging khi chạy test | Cao | `tests/conftest.py` bắt buộc tên DB là `exam_test`, khác host/DB với `DATABASE_URL` và yêu cầu `ALLOW_TEST_DB_RESET=yes` (được test bởi `test_database_reset_guard`). |
| Học viên mất mạng hoặc tải lại trang khi đang thi | Cao | Lưu tạm `localStorage` kết hợp API batch resync `POST /api/attempts/<id>/answers` và khôi phục từ server (`test_ac_2_7_batch_resync_after_offline_and_history_accuracy`). |
| Sửa đáp án câu hỏi trong Admin làm gãy lịch sử bài thi cũ | Trung bình | Cập nhật `QuestionOption` tại chỗ (in-place update) thay vì xóa-tạo lại khi đã có `AttemptAnswer` tham chiếu (`test_admin_question_inplace_option_update_with_attempt_answer`). |
| Rò rỉ khóa bí mật Supabase hoặc truy cập trái phép file PDF | Cao | Chỉ ký URL ngắn hạn ở server sau khi kiểm tra `@login_required` và trạng thái `is_active` của tài liệu & môn học (`tests/test_material_storage.py`). |
