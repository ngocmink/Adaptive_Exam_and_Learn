# Báo cáo Lỗi & Ghi nhận Kỹ thuật (Bug Report & Observations — Sprint 1–3)

> **Ánh xạ Checklist:** Dòng **24 — Bug report** (Mục 9: Báo cáo kiểm thử)  
> **Commit rà soát:** `2d552da` (`2d552dae14759f9365f03d4ced81d562eeb02daf` — Hoàn thiện Sprint 3)  
> **Tổng kết lỗi:** **8/8 lỗi chức năng & kỹ thuật đã phát hiện và khắc phục dứt điểm (Closed / Verified)** · **0 lỗi Critical / High đang mở** · **5 ghi nhận kỹ thuật & cải tiến nhẹ (`OBS-01..OBS-05`)**

---

## 1. Bảng Tổng hợp Lỗi đã Phát hiện & Khắc phục (`BUG-001` .. `BUG-008`)

Toàn bộ 8 lỗi được truy vết trực tiếp từ lịch sử phát triển & kiểm thử trên nhánh `main` và đã được tái kiểm thử hồi quy thành công trên phiên bản Sprint 3 (`2d552da`):

| Mã lỗi | Mã nội bộ (Git) | Mức độ (Severity) | Phân hệ / File bị ảnh hưởng | Mô tả lỗi | Bản vá (Commit) | Trạng thái tái kiểm thử (`2d552da`) |
|---|---|---|---|---|---|---|
| **BUG-001** | `DEF-01` | **Medium** | Subjects & Lessons (`app/subject_routes.py`) | Endpoint `GET /api/lessons` bỏ qua âm thầm khi truyền `subject_id` không hợp lệ (`subject_id=x`) và trả cả bài học trạng thái `draft` ra phía học viên (`TC-10`). | `6cc3e2a` — Dùng `positive_int('subject_id')` (trả `400` khi sai) và lọc chặt `Lesson.status == 'published'`. | **Verified / Closed** (`QA-03`) |
| **BUG-002** | `DEF-02` | **Medium** | Library Search (`app/library/routes.py`) | Tìm kiếm trên `/api/materials` và `/api/assessments` nội suy trực tiếp chuỗi `search` vào `ILIKE '%...%'` mà không thoát wildcard `%`, `_` (`TC-13`). | `6cc3e2a` — Bổ sung `_escape_like()` và `_unaccent_contains()` với `escape="!"` cho cả hai endpoint. | **Verified / Closed** (`QA-04`) |
| **BUG-003** | `DEF-03` | **High** | Auth / Session (`app/common/decorators.py`) | `get_current_user()` không kiểm tra kiểu của `session["user_id"]`; giá trị chuỗi không phải số nguyên hoặc `bool` có thể gây lỗi ngoại lệ thay vì `401` (`TC-05`). | `6cc3e2a` — Kiểm tra `isinstance(raw_user_id, bool)` và ép kiểu `int(raw_user_id)` trả `None` an toàn. | **Verified / Closed** (`QA-05`) |
| **BUG-004** | `DEF-04` | **High** | Admin Assessments (`app/admin/routes.py`) | `create_assessment` và `update_assessment` chưa kiểm tra câu hỏi được gán có tồn tại và thuộc cùng `subject_id` với đề thi (`TC-29`). | `6cc3e2a` — Bổ sung `_validate_assessment_questions_subject()` cho cả thao tác tạo, sửa câu hỏi và đổi môn. | **Verified / Closed** (`QA-06`) |
| **BUG-005** | `DEF-06` | **High** | Exam Results (`app/library/routes.py`) | Trang `/quiz/results` chỉ duyệt danh sách câu hỏi đang `active` hiện tại, nên khi quản trị viên ẩn mềm hoặc gỡ câu hỏi sau khi học viên nộp bài thì lịch sử bị mất câu (`TC-38`). | `6cc3e2a` — Tái dựng `review_list` từ `AttemptAnswer` đã lưu của phiên thi và gắn cờ `is_retired`. | **Verified / Closed** (`QA-09`) |
| **BUG-006** | `DEF-07` | **Medium** | Excel Importer (`import_database_excel.py`) & Migration (`20261116_01`) | (a) Chạy lại `import_database_excel` khi đổi đáp án đúng vi phạm `uq_question_options_one_correct`; (b) `flask db downgrade` phiên bản `20261116_01` lỗi tên constraint do thiếu `op.f(...)` (`TC-51, 52`). | `6cc3e2a` — Hạ cờ `is_correct=False` + `flush()` theo nhóm câu hỏi trước khi cập nhật; dùng `op.f(...)` trong `downgrade()`. | **Verified / Closed** (`QA-11`, `QA-12`) |
| **BUG-007** | *(Hotfix)* | **High** | Library Serialization (`app/library/routes.py`) | Phát sinh `NameError` trong `_material_data()` do tham chiếu sai tên biến thay vì `display_title`. | `3d04e11` — Sửa tham chiếu sang `display_title`. | **Verified / Closed** (`pytest` 100/100) |
| **BUG-008** | *(Sprint 2 Hardening)* | **High** | Exam Security & UX (`library/routes.py`, `admin/read_routes.py`, `js/quiz.js`) | Thiếu chốt tự động phiên quá hạn khi đóng tab, thiếu chặn nộp trễ sau deadline, thiếu trạng thái UX offline/autosave và CI tự động. | `34225dd` — Chốt deadline nghiêm ngặt phía server, tự chốt trong `overview()`, bổ sung banner offline + `flushDirtyAnswers` và CI `.github/workflows/ci.yml`. | **Verified / Closed** (`test_sprint_acceptance_criteria.py` 10/10) |

> **Ghi nhận sau rà soát Sprint 3 (`2d552da`):** Toàn bộ các tính năng Sprint 3 (`TC-46..TC-50`: phân loại đề & tài liệu bổ trợ, luyện tập thích ứng, phân tích kết quả & gợi ý `LearningRule`, thống kê `/admin/analytics`) đã được triển khai hoàn chỉnh và vượt qua **100%** ca kiểm thử tự động (`test_sprint3_features.py` 4/4) cùng kiểm chứng QA trực tiếp (`QA-13..QA-15`), không phát sinh lỗi `Critical`/`High`/`Medium`. Các mục trước đây bị chặn (`OBS-04` cũ về tính năng Sprint 3) đã được **đóng hoàn toàn**.

---

## 2. Các Ghi nhận Kỹ thuật & Cải tiến nhẹ (`OBS-01` .. `OBS-05`)

Các mục dưới đây **không phải lỗi chặn luồng chính** (mức Low/Minor/Governance), được ghi nhận minh bạch để tối ưu hóa trong các đợt bảo trì tiếp theo:

### OBS-01 (Policy `D-02` / `TC-30`): Cho phép tạo đề thi active với 0 câu hỏi
- **Mức độ:** Minor / Policy Decision (`D-02`)
- **Vị trí:** `app/admin/routes.py::create_assessment`, `update_assessment`
- **Hiện trạng (`QA-07`):** `POST /api/admin/assessments` với `"question_ids": []` trả `201`. Phía học viên đã xử lý an toàn (không chia 0 và không mở phiên thi nếu rỗng), nhưng đề rỗng vẫn có thể hiện ngoài danh mục nếu để `is_active=True`.
- **Đề xuất:** Khi chốt chính sách `D-02`, chặn `is_active=True` khi số câu hỏi bằng 0 (`400`).

### OBS-02 (`TC-53`): Endpoint `/health` là liveness check nhẹ, chưa truy vấn PostgreSQL
- **Mức độ:** Low / Operational
- **Vị trí:** `app/__init__.py#L91-L98`
- **Hiện trạng:** `GET /health` trả `200 {"service": "adaptive-exam"}` không thực thi `SELECT 1`. Phù hợp probe khởi động Render nhưng chưa phản ánh mất kết nối DB.
- **Đề xuất:** Cân nhắc bổ sung `/health/ready` kiểm tra kết nối PostgreSQL khi vận hành production.

### OBS-03: Đổi `subject_id` của câu hỏi đang gắn trong đề thi cũ
- **Mức độ:** Minor (Edge case quản trị)
- **Vị trí:** `app/admin/routes.py#L598-L604`
- **Hiện trạng:** `PUT /api/admin/questions/<id>` khi đổi `subject_id` tự dọn `QuestionLesson` nhưng chưa kiểm tra câu hỏi có còn nằm trong `assessment_questions` của một đề thuộc môn cũ hay không.
- **Đề xuất:** Trả `409 Conflict` nếu câu hỏi đang thuộc ít nhất một đề thi của môn cũ.

### OBS-04 *(Mới — Rà soát Sprint 3 `2d552da`)*: File `.github/workflows/ci.yml` chưa liệt kê 2 file Sprint 3 trong bước syntax check
- **Mức độ:** Low / CI Hygiene
- **Vị trí:** `.github/workflows/ci.yml#L56-L57`
- **Hiện trạng:** Bước `Syntax check Python and JavaScript` mới liệt kê 6 file Python và 4 file JS từ Sprint 2, chưa bổ sung tường minh `app/common/adaptive.py` và `js/practice.js` (dù bước `pytest -q` vẫn import và kiểm thử toàn bộ `adaptive.py`). Trong đợt kiểm chứng cục bộ (`syntax-check.log`), cả 12 module Python và 7 file JS đã chạy sạch `19/19 PASS`.
- **Đề xuất:** Cập nhật `.github/workflows/ci.yml` thêm `app/common/adaptive.py` vào `py_compile` và `js/practice.js` vào `node --check`.

### OBS-05 *(Mới — Rà soát Sprint 3 `2d552da` & Governance `TC-55`)*: Validate `subject_id` khi cập nhật `LearningRule` & Hồ sơ rà soát bản quyền học liệu
- **Mức độ:** Low / Minor & Governance
- **Chi tiết:**
  1. Tại `app/admin/routes.py#L986-L988` (`update_learning_rule`), nhánh cập nhật `subject_id` chưa kiểm tra `db.session.get(Subject, ...)` trước khi `commit()` (khác với `create_learning_rule` đã kiểm tra tường minh ở dòng 932), nên nếu truyền `subject_id` không tồn tại sẽ dựa vào ngoại lệ FK của PostgreSQL thay vì trả `400` với thông điệp tiếng Việt.
  2. Hạng mục `TC-55` (`US-25.AC5`): Hồ sơ xác nhận nguồn gốc & quyền sử dụng các file học liệu PDF/Excel cần nhóm ghi nhận thủ công trong sổ nguồn trước khi công khai rộng rãi.

---

## 3. Thống kê Mức độ Nghiêm trọng (Defect Summary Matrix)

| Mức độ | Đã phát hiện | Đã sửa & Tái kiểm thử (Closed) | Đang mở (Open) |
|---|---:|---:|---:|
| **Critical / Blocker** | 0 | 0 | **0** |
| **High** | 5 (`BUG-003`, `004`, `005`, `007`, `008`) | 5 | **0** |
| **Medium** | 3 (`BUG-001`, `002`, `006`) | 3 | **0** |
| **Low / Minor (Observations)** | 5 (`OBS-01..05`) | — | 5 ghi nhận tối ưu & governance (không chặn release) |
| **Tổng lỗi chức năng** | **8** | **8 (100%)** | **0** |
