# Báo cáo Lỗi & Nhật ký Khắc phục QA (Bug Report) — Hệ thống VISE

- **Mã học phần / Nhóm**: `172880` — Nhóm 18
- **Dự án**: Adaptive Exam and Learn (`VISE`)
- **Ánh xạ Checklist**: Dòng **24 — Bug report** (Mục 9: Báo cáo kiểm thử)
- **Phạm vi rà soát**: Toàn bộ Sprint 1 (Foundation), Sprint 2 (Core Exam Flow) và Sprint 3 (Adaptive Practice, LearningRule & Analytics)
- **Baseline tái kiểm thử**: Nhánh `main` (sau tích hợp Sprint 3 `2d552da` và đồng bộ tài liệu `458f98f`)
- **Tổng kết**: **8/8 lỗi phần mềm đã khắc phục & tái kiểm thử đạt (`Verified / Closed`)** · **1 mục chuyển sang quyết định nghiệp vụ (`DEF-05` / `D-02`)** · **0 lỗi `Critical` / `High` / `Medium` tồn đọng**

---

## 1. Thống kê Tổng hợp theo Mức độ Nghiêm trọng (Defect Summary)

| Mức độ (Severity) | Số lượng phát hiện | Đã sửa & Xác minh (`Verified / Closed`) | Phân loại Chính sách (`By Design`) | Đang mở (`Open`) |
| --- | :---: | :---: | :---: | :---: |
| **Critical (Nghiêm trọng / Sập hệ thống)** | 0 | 0 | 0 | **0** |
| **High (Cao / Sai lệch nghiệp vụ hoặc bảo mật)** | 5 (`DEF-03`, `DEF-04`, `DEF-06`, `HOTFIX-01`, `HARDEN-01`) | **5** | 0 | **0** |
| **Medium (Trung bình / Validate biên, lọc & migration)** | 3 (`DEF-01`, `DEF-02`, `DEF-07`) | **3** | 0 | **0** |
| **Low / Policy (`D-02` — Quy ước nghiệp vụ)** | 1 (`DEF-05`) | — | **1** (`OBS-01`) | **0** |
| **Tổng cộng** | **9** | **8 (100% lỗi kỹ thuật)** | **1** | **0** |

> [!NOTE]
> **Giải trình mã `DEF-05` trong thông điệp commit `6cc3e2a` (`fix: resolve Sprint 1-2 QA defects (DEF-01..DEF-04, DEF-06, DEF-07)`):**  
> Trong đợt kiểm thử nghiệm thu cuối Sprint 2 (đối chiếu bộ 55 ca nghiệm thu `TC-01..TC-55`), nhóm QA lập danh sách 7 phiếu rà soát `DEF-01..DEF-07`. Trong đó **6 phiếu là lỗi kỹ thuật** (`DEF-01..DEF-04, DEF-06, DEF-07`) được lập trình viên khắc phục trong commit `6cc3e2a`. Riêng phiếu **`DEF-05`** (ứng với `TC-30`: `POST /api/admin/assessments` cho phép lưu khung đề thi chưa gắn câu hỏi) sau khi kiểm chứng thực tế cho thấy phía học viên (`/quiz`) đã chặn mở phiên thi rỗng an toàn và không phát sinh lỗi chia cho `0`, đồng thời giảng viên có nhu cầu tạo khung đề trước rồi gắn câu hỏi sau. Do đó nhóm thống nhất phân loại `DEF-05` là **`By Design / Chờ chốt chính sách D-02` (`OBS-01`)**, không can thiệp khóa cứng trong `6cc3e2a`.

---

## 2. Bảng Danh mục Toàn bộ Lỗi & Phiếu QA (`Sprint 1 – Sprint 3`)

| Mã lỗi | Mức độ | Phân hệ / File ảnh hưởng | Tóm tắt lỗi | Ca test phát hiện | Người báo → Người sửa | Commit sửa | Trạng thái |
| --- | :---: | --- | --- | --- | --- | :---: | :---: |
| **`HOTFIX-01`** | **High** | Thư viện học liệu (`app/library/routes.py`) | Lỗi `NameError: name 'dynamic_title' is not defined` trong `_material_data()` khi serialize danh sách tài liệu | `FUNC-12`, `FUNC-56` (`TC-12`) | Nguyễn Hữu Nam → Nguyễn Ngọc Minh | `3d04e11` (17/11/2026) | **Verified / Closed** |
| **`HARDEN-01`** | **High** | Thư viện & Thi trực tuyến (`app/library/routes.py`, `app/admin/read_routes.py`, `js/quiz.js`) | Lọc `lesson_id` join trực tiếp `LessonMaterial` dễ gây nhân bản dòng; chưa ẩn học liệu khi môn cha `is_active=False`; thiếu tự động chốt bài quá hạn khi học viên đóng tab trình duyệt | `FUNC-22`, `INT-33`, `INT-34` (`TC-14`, `TC-37`) | QA Nhóm 18 → Nguyễn Ngọc Minh | `34225dd` (24/11/2026) | **Verified / Closed** |
| **`DEF-01`** | **Medium** | Danh mục Bài học (`app/subject_routes.py`) | `GET /api/lessons` âm thầm bỏ qua `subject_id` sai định dạng (`subject_id=x`) và trả lộ cả bài học trạng thái `draft` cho học viên | `TC-10` | QA Nhóm 18 → Nguyễn Đức Bảo Phong | `6cc3e2a` (01/12/2026) | **Verified / Closed** |
| **`DEF-02`** | **Medium** | Tìm kiếm Kho học tập (`app/library/routes.py`) | Tìm kiếm `/api/materials` và `/api/assessments` nối trực tiếp chuỗi vào `ILIKE '%...%'` mà không escape ký tự đại diện `%` và `_` | `FUNC-23` (`TC-13`) | QA Nhóm 18 → Nguyễn Đức Bảo Phong | `6cc3e2a` (01/12/2026) | **Verified / Closed** |
| **`DEF-03`** | **High** | Xác thực & Phiên (`app/common/decorators.py`) | `get_current_user()` chưa chặn giá trị `session["user_id"]` bị giả mạo kiểu `bool` hoặc chuỗi phi số, có thể gây `ValueError`/`TypeError` (`500`) thay vì trả `401` | `FUNC-10` (`TC-05`) | QA Nhóm 18 → Nguyễn Đức Bảo Phong | `6cc3e2a` (01/12/2026) | **Verified / Closed** |
| **`DEF-04`** | **High** | Quản trị Đề thi (`app/admin/routes.py`) | `create_assessment()` và `update_assessment()` cho phép gắn câu hỏi không tồn tại hoặc thuộc môn học khác với môn của đề thi | `TC-29` | QA Nhóm 18 → Nguyễn Đức Bảo Phong | `6cc3e2a` (01/12/2026) | **Verified / Closed** |
| **`DEF-05`** | **Low (Policy)** | Quản trị Đề thi (`app/admin/routes.py`) | `POST /api/admin/assessments` cho phép lưu đề thi với mảng `question_ids: []` (`201 Created`) | `TC-30` | QA Nhóm 18 → PO / Tech Lead rà soát | *Không sửa code* (`D-02` / `OBS-01`) | **By Design / Closed** |
| **`DEF-06`** | **High** | Xem lại Kết quả thi (`app/library/routes.py`) | Trang `/quiz/results` chỉ dựng danh sách câu hỏi từ câu hỏi đang `active` của đề hiện tại, làm mất câu hỏi lịch sử nếu giảng viên ẩn/gỡ câu hỏi sau khi học viên đã nộp bài | `FUNC-58` (`TC-38`) | QA Nhóm 18 → Nguyễn Đức Bảo Phong | `6cc3e2a` (01/12/2026) | **Verified / Closed** |
| **`DEF-07`** | **Medium** | Nạp Excel & Migration (`app/seed/import_database_excel.py`, `migrations/versions/20261116_01_material_storage.py`) | (a) Chạy lặp `import_database_excel` khi đổi đáp án đúng vi phạm unique index `uq_question_options_one_correct`; (b) `flask db downgrade` lỗi tên check constraint do thiếu `op.f(...)` | `INT-02`, `INT-14` (`TC-51`, `TC-52`) | QA Nhóm 18 → Nguyễn Đức Bảo Phong | `6cc3e2a` (01/12/2026) | **Verified / Closed** |

---

## 3. Hồ sơ Chi tiết Từng Lỗi & Cách Tái hiện (Detailed Defect Records)

### 3.1. `DEF-01` — Lộ bài học nháp (`draft`) và bỏ qua tham số `subject_id` sai trên `GET /api/lessons`
- **Mức độ**: `Medium` · **Phân hệ**: `F-02` (`US-05`) · **File**: `app/subject_routes.py`
- **Bước tái hiện**:
  1. Tạo 1 môn học đang hoạt động `S1` có bài học `L1 (status="published")` và `L2 (status="draft")`.
  2. Gửi request `GET /api/lessons?subject_id=S1` với tư cách học viên hoặc chưa đăng nhập.
  3. Gửi tiếp request `GET /api/lessons?subject_id=abc` (tham số sai kiểu số nguyên).
- **Kết quả trước khi sửa**: Bước 2 trả về cả bài nháp `L2`; Bước 3 bắt `except (ValueError, TypeError): pass` nên âm thầm bỏ bộ lọc và trả toàn bộ bài học của mọi môn (`200 OK`).
- **Kết quả mong đợi**: Chỉ trả bài học có `Lesson.status == 'published'` thuộc môn `is_active=True`; trả `400 Bad Request` khi `subject_id` không phải số nguyên dương.
- **Nguyên nhân gốc rễ**: Điều kiện `.where(..., Lesson.status.in_(['published', 'draft']))` chưa tách quyền người học và khối `try/except` nuốt lỗi ép kiểu `int(subject_id)`.
- **Bản vá (`6cc3e2a`)**: Sử dụng helper chuẩn `subject_id = positive_int('subject_id')` và siết điều kiện `.where(Subject.is_active.is_(True), Lesson.status == 'published')`.
- **Xác minh hồi quy**: `QA-03` (`subject_id=x` → `400`, chỉ trả `['L1', 'L4']` trạng thái `published`) — **PASS**.

### 3.2. `DEF-02` — Chưa escape ký tự đại diện SQL `LIKE` (`%`, `_`) khi tìm kiếm tài liệu & đề thi
- **Mức độ**: `Medium` · **Phân hệ**: `F-02` (`US-06`, `US-08`) · **File**: `app/library/routes.py`
- **Bước tái hiện**:
  1. Kho học liệu có tài liệu tiêu đề `"Đạt 100% điểm Giải tích"` và `"Tài liệu cơ bản"`.
  2. Gọi `GET /api/materials?search=%25` (tìm ký tự `%` theo nghĩa đen) hoặc `GET /api/assessments?search=_`.
- **Kết quả trước khi sửa**: Truy vấn khớp toàn bộ bản ghi trong bảng vì `%` và `_` được PostgreSQL hiểu là wildcard của `ILIKE`.
- **Kết quả mong đợi**: Ký tự `%` và `_` do người dùng nhập phải được đối sánh theo ký tự văn bản thực (literal character).
- **Nguyên nhân gốc rễ**: Biểu thức `func.unaccent(Material.title).ilike(func.unaccent("%{}%".format(search)))` không thoát ký tự đặc biệt trước khi bọc `%...%`.
- **Bản vá (`6cc3e2a`)**: Bổ sung bộ hàm `_escape_like(value)` (thoát `!`, `%`, `_`) và `_unaccent_contains(column, search)` với `escape="!"`, áp dụng đồng bộ cho cả `/api/materials` và `/api/assessments`.
- **Xác minh hồi quy**: `tests/test_deva.py::test_accent_insensitive_search_and_literal_wildcard` & `QA-04` — **PASS**.

### 3.3. `DEF-03` — Xử lý thiếu an toàn khi `session["user_id"]` chứa kiểu `bool` hoặc chuỗi phi số
- **Mức độ**: `High` · **Phân hệ**: `F-01` (`US-02`, `US-04`) · **File**: `app/common/decorators.py`
- **Bước tái hiện**:
  1. Trong kiểm thử bảo mật phiên, thiết lập `session["user_id"] = "not-a-number"` hoặc `session["user_id"] = True`.
  2. Gửi request tới một endpoint có `@login_required` hoặc `@role_required`.
- **Kết quả trước khi sửa**: Giá trị `True` trong Python là lớp con của `int` (`int(True) == 1` → có nguy cơ khớp nhầm user `id=1`), còn chuỗi `"not-a-number"` truyền thẳng xuống truy vấn khóa chính kiểu `INTEGER` của PostgreSQL gây lỗi ngoại lệ.
- **Kết quả mong đợi**: Từ chối phiên không hợp lệ một cách an toàn (`get_current_user()` trả `None` → API trả `401 Unauthorized`).
- **Nguyên nhân gốc rễ**: `get_current_user()` chỉ kiểm tra `if user_id is None:` mà chưa kiểm tra `isinstance(raw_user_id, bool)` và ép kiểu `int(...)` có bắt lỗi.
- **Bản vá (`6cc3e2a`)**: Kiểm tra tường minh `if raw_user_id is None or isinstance(raw_user_id, bool): return None` và bọc `int(raw_user_id)` trong `try / except (TypeError, ValueError)`.
- **Xác minh hồi quy**: `tests/test_deva.py::test_anonymous_and_forged_role` & `QA-05` — **PASS**.

### 3.4. `DEF-04` — Thiếu kiểm tra ràng buộc cùng môn học giữa Đề thi và Câu hỏi khi tạo/cập nhật đề
- **Mức độ**: `High` · **Phân hệ**: `F-03` (`US-11`, `BR-06`) · **File**: `app/admin/routes.py`
- **Bước tái hiện**:
  1. Đăng nhập tài khoản `teacher` hoặc `admin`.
  2. Tạo câu hỏi `Q_Chem` thuộc môn Hóa học (`subject_id = 2`).
  3. Gọi `POST /api/admin/assessments` tạo đề thi môn Giải tích (`subject_id = 1`) với `question_ids: [Q_Chem.id]`, hoặc gọi `PUT /api/admin/assessments/<id>` đổi `subject_id` của đề sang môn khác khi đề đã chứa câu hỏi môn cũ.
- **Kết quả trước khi sửa**: Hệ thống cho phép lưu đề thi chứa câu hỏi khác môn (hoặc lỗi FK thô của DB nếu `question_id` không tồn tại).
- **Kết quả mong đợi**: Trả `400 Bad Request` kèm thông báo tiếng Việt rõ ràng, rollback toàn bộ giao dịch.
- **Nguyên nhân gốc rễ**: `create_assessment()` và `update_assessment()` mới parse danh sách ID qua `_parse_assessment_questions()` mà chưa đối chiếu `Question.subject_id == assessment.subject_id`.
- **Bản vá (`6cc3e2a`)**: Bổ sung hàm `_validate_assessment_questions_subject(subject_id, q_items)` kiểm tra sự tồn tại và tính đồng nhất `subject_id` ở cả 3 nhánh: tạo mới đề thi, cập nhật danh sách câu hỏi và đổi `subject_id` của đề thi hiện có.
- **Xác minh hồi quy**: `QA-06` (`TC-29` tạo đề môn `S1` gắn câu hỏi môn `S2` → `400 Bad Request`) — **PASS**.

### 3.5. `DEF-05` — Phân loại chính sách đối với thao tác lưu khung đề thi `0` câu hỏi (`By Design / D-02`)
- **Mức độ**: `Low (Policy Decision D-02)` · **Phân hệ**: `F-03` (`US-11`) · **File**: `app/admin/routes.py`
- **Hiện trạng kiểm chứng (`QA-07` / `TC-30`)**:
  - Giảng viên gọi `POST /api/admin/assessments` với `question_ids: []` nhận `201 Created` (hỗ trợ quy trình tạo khung đề thi trước, biên soạn và gán câu hỏi sau).
  - Kiểm chứng an toàn phía người học: `app/library/routes.py` và trang `/quiz`, `/quiz/results` đều xử lý mẫu số `0` an toàn (không có lỗi `ZeroDivisionError` và không tạo lượt thi hỏng).
- **Quyết định xử lý**: Giữ nguyên hành vi linh hoạt cho giảng viên trong phạm vi hiện tại, ghi nhận thành quyết định chính sách `D-02` / `OBS-01` (nếu cần siết ở phiên bản sau sẽ chỉ chặn khi bật cờ xuất bản `is_active=True` trên đề `0` câu).

### 3.6. `DEF-06` — Mất câu hỏi trên trang kết quả lịch sử `/quiz/results` khi câu hỏi bị ẩn hoặc gỡ khỏi đề
- **Mức độ**: `High` · **Phân hệ**: `F-05` (`US-18`, `BR-09`, `BR-12`) · **File**: `app/library/routes.py`
- **Bước tái hiện**:
  1. Học viên làm và nộp hoàn tất đề thi gồm 4 câu hỏi `Q1..Q4` (`Attempt` đạt trạng thái `completed`, lưu 4 bản ghi `AttemptAnswer`).
  2. Giảng viên vào `/admin` ẩn mềm câu `Q1` (`DELETE /api/admin/questions/<Q1>` → `is_active=False`) hoặc gỡ `Q1` khỏi đề thi.
  3. Học viên mở lại `/quiz/results?attempt_id=<id>` từ trang Lịch sử làm bài.
- **Kết quả trước khi sửa**: Trang kết quả chỉ hiển thị 3 câu `Q2..Q4`, lệch so với `attempt.total_questions = 4` và làm sai lệch `wrong_count`.
- **Kết quả mong đợi**: Lịch sử bài thi đã nộp phải bảo toàn đầy đủ cả 4 câu hỏi, đáp án học viên đã chọn, đáp án đúng và lời giải thích tại thời điểm làm bài.
- **Nguyên nhân gốc rễ**: `quiz_results()` lặp qua `_assessment_active_questions(assessment)` (chỉ lấy các câu hiện còn `is_active=True` trong đề) thay vì dựng từ tập `AttemptAnswer` đã ghi nhận của lượt thi.
- **Bản vá (`6cc3e2a`)**: Tái cấu trúc `quiz_results()` ưu tiên dựng `review_list` từ các bản ghi `AttemptAnswer` của `attempt.id` (nạp eager `selectinload(Question.options)`), sắp xếp theo `AssessmentQuestion.order_num` (fallback `ans.id`) và gắn cờ `is_retired = (not q.is_active) or (aq is None)`.
- **Xác minh hồi quy**: `QA-09` (`TC-38`: sau khi xóa mềm `Q1`, `/quiz/results` vẫn trả `200` và hiển thị đủ 4 thẻ câu hỏi) — **PASS**.

### 3.7. `DEF-07` — Vi phạm Unique Constraint khi import lặp Excel đổi đáp án đúng & lỗi tên Constraint khi Alembic downgrade
- **Mức độ**: `Medium` · **Phân hệ**: `F-03` & `EN-01` (`US-25`) · **File**: `app/seed/import_database_excel.py`, `migrations/versions/20261116_01_material_storage.py`
- **Bước tái hiện**:
  1. **(a) Importer**: Chạy `flask import-db` lần 1 với câu `Q1` có `Option 1 (is_correct=True)`. Sửa file Excel đổi đáp án đúng của `Q1` sang `Option 2 (is_correct=True)`, `Option 1 (is_correct=False)` nhưng thứ tự dòng khiến `Option 2` hoặc một option mới được cập nhật `True` trước khi option cũ hạ xuống `False` → chạy lại `flask import-db`.
  2. **(b) Migration**: Chạy `flask db downgrade 20261115_01` từ revision `20261116_01` (Supabase material storage).
- **Kết quả trước khi sửa**: (a) PostgreSQL ném `IntegrityError` vi phạm partial unique index `uq_question_options_one_correct` do `db.session.flush()` chạy từng dòng khiến tại một thời điểm có 2 đáp án cùng `is_correct=True`; (b) `op.drop_constraint('ck_materials_file_source', ...)` thất bại do quy ước naming convention của SQLAlchemy đặt tiền tố tên constraint.
- **Bản vá (`6cc3e2a`)**:
  - Gom nhóm `option_rows_by_q` theo từng `question_id`; nếu đợt import có đáp án đúng mới, hạ toàn bộ `existing.is_correct = False` của câu hỏi đó và `db.session.flush()` trước khi cập nhật/thêm từng phương án.
  - Sửa `downgrade()` trong `20261116_01_material_storage.py` sang `op.drop_constraint(op.f('ck_materials_file_source'), ...)` và `op.drop_constraint(op.f('ck_materials_storage_pair'), ...)`.
- **Xác minh hồi quy**: `QA-11` (`TC-51` import lặp đảo đáp án đúng) & `QA-12` (`TC-52` downgrade → upgrade thành công) — **PASS**.

### 3.8. `HOTFIX-01` — Lỗi `NameError` biến `dynamic_title` trong `_material_data()`
- **Mức độ**: `High` · **Phân hệ**: `F-02` (`US-06`) · **File**: `app/library/routes.py`
- **Bước tái hiện**: Gọi `GET /api/materials` ngay sau khi hợp nhất tính năng đồng bộ tiêu đề tài liệu linh hoạt theo bài học.
- **Nguyên nhân & Bản vá (`3d04e11`)**: Khi đổi tên biến cục bộ sang `display_title` ở commit trước (`2f820c9`), dictionary trả về tại dòng 249 vẫn giữ `"title": dynamic_title` gây `NameError`. Đã sửa thành `"title": display_title`.
- **Xác minh hồi quy**: `tests/test_deva.py::test_filters_pagination_and_stable_order` & `tests/test_sprint_acceptance_criteria.py::test_ac_1_7_...` — **PASS**.

### 3.9. `HARDEN-01` — Củng cố bộ lọc `lesson_id`, tính nhất quán `Subject.is_active` và tự chốt bài quá hạn phía server
- **Mức độ**: `High` · **Phân hệ**: `F-02`, `F-04` (`US-06`, `US-15`) · **File**: `app/library/routes.py`, `app/admin/read_routes.py`, `js/quiz.js`
- **Nguyên nhân & Bản vá (`34225dd`)**:
  1. Thay `stmt.join(LessonMaterial, ...)` trong `list_materials()` bằng truy vấn con `Material.id.in_(select(LessonMaterial.material_id).where(...))` để loại bỏ nguy cơ nhân bản bản ghi hoặc xung đột alias SQL khi tài liệu gắn nhiều bài học.
  2. Bổ sung kiểm tra `Subject.is_active.is_(True)` xuyên suốt `reading_page()`, `material_detail()`, `list_materials()`, `quiz_page()`, `list_assessments()`, `assessment_detail()`.
  3. Bổ sung `finalize_all_expired_attempts()` và kiểm tra chặt `now >= deadline` phía server để tự động thu bài, chấm điểm cho cả trường hợp học viên tắt trình duyệt khi đang thi; đồng thời thiết lập pipeline CI `.github/workflows/ci.yml`.
- **Xác minh hồi quy**: Toàn bộ 10 ca trong `tests/test_sprint_acceptance_criteria.py` — **10/10 PASS**.

---

## 4. Ghi nhận Kỹ thuật Nhẹ & Cải tiến Hậu Nghiệm thu (`OBS-01..OBS-04`)

Các mục dưới đây ở mức `Low / Minor` (không ảnh hưởng tính đúng đắn của bất kỳ luồng nghiệp vụ nào trong Sprint 1–3), được nhóm ghi nhận minh bạch phục vụ hướng phát triển tiếp theo:

1. **`OBS-01` (`DEF-05` / Chính sách `D-02`)**: Nếu muốn chặn xuất bản đề rỗng ở phiên bản sau, có thể thêm điều kiện yêu cầu `len(q_items) >= 1` khi `is_active=True` trong `create_assessment` / `update_assessment`.
2. **`OBS-02` (Mở rộng danh sách `py_compile` / `node --check` trong `.github/workflows/ci.yml`)**: Bước kiểm tra cú pháp nhanh trong `ci.yml` hiện liệt kê các file cốt lõi từ Sprint 2 (bước `pytest -q` kế tiếp vẫn nạp và kiểm thử đầy đủ `app/common/adaptive.py`); có thể bổ sung tường minh `app/common/adaptive.py` và `js/practice.js` vào dòng lệnh syntax check của CI.
3. **`OBS-03` (Readiness Probe `/health`)**: Endpoint `GET /health` hiện đóng vai trò liveness probe nhẹ cho Render (`200 {"service": "adaptive-exam"}`); khi mở rộng quy mô có thể thêm `/health/ready` thực thi `SELECT 1` tới PostgreSQL.
4. **`OBS-04` (Quản trị nguồn học liệu `TC-55` / `US-25.AC5`)**: Duy trì sổ kiểm duyệt nguồn gốc & bản quyền tài liệu PDF trước khi mở truy cập công khai bên ngoài phạm vi môn học.
