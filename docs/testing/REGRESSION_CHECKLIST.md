# Danh mục Kiểm thử Hồi quy (Regression Checklist) — Hệ thống VISE

- **Mã học phần / Nhóm**: `172880` — Nhóm 18
- **Dự án**: Adaptive Exam and Learn (`VISE`)
- **Ánh xạ Checklist**: Dòng **26 — Regression checklist** (Mục 9: Báo cáo kiểm thử)
- **Cơ chế tự động hóa**: Kích hoạt tự động trên mọi lượt `push` / `pull_request` vào nhánh `main` qua GitHub Actions (`.github/workflows/ci.yml`) trên PostgreSQL 16 cô lập (`exam_test`)

---

## 1. Tổng hợp Hồi quy qua 3 Mốc Tích hợp Lớn (Milestone Regression Matrix)

Bảng dưới đây ghi nhận tiến trình mở rộng bộ kiểm thử hồi quy qua 3 mốc lớn của dự án, chứng minh việc bổ sung tính năng mới hoặc vá lỗi ở Sprint sau **không làm thoái lui (break)** bất kỳ chức năng nào đã nghiệm thu ở Sprint trước:

| Mốc hồi quy | Thời điểm & Commit chốt | Thay đổi kiến trúc / Tính năng mới tích hợp | Quy mô bộ Pytest tự động | Kiểm thử UI & E2E | Kết quả Hồi quy |
| --- | --- | --- | :---: | :---: | :---: |
| **Mốc R1 — Chốt Sprint 1 (Foundation & Supabase PDF)** | `17/11/2026` (`0d9b1c0` → `3d04e11`) | Lược đồ 13 bảng PostgreSQL, Auth/CSRF/RBAC, cây `Subject → Lesson`, Kho học liệu tìm kiếm bỏ dấu, ký URL đọc PDF riêng tư qua Supabase Storage, vá `HOTFIX-01` | **79 / 79 Pass** (`test_deva.py`: 45, `test_material_storage.py`: 34) | `UI-01..07`, `UI-17` đạt; `E2E-01` đạt | **PASS (0 thoái lui)** |
| **Mốc R2 — Chốt Sprint 2 & Khắc phục 6 lỗi QA** | `01/12/2026` (`1d92fae` → `34225dd` → `6cc3e2a`) | Cổng quản trị `/admin`, thi trực tuyến `/quiz` có bấm giờ, autosave & offline batch resync, tự thu bài hết giờ, `/quiz/results`, `/history`, thiết lập CI và vá 6 lỗi QA (`DEF-01..04, 06, 07`) | **96 / 96 Pass** (`+7` ca `test_admin_and_exam.py`, `+10` ca `test_sprint_acceptance_criteria.py`) | `UI-01..11`, `UI-15`, `UI-17..18` đạt; `E2E-01..02` đạt | **PASS (79/79 ca S1 giữ nguyên xanh)** |
| **Mốc R3 — Tích hợp Sprint 3 & Nghiệm thu tổng thể** | `06–14/12/2026` (`2d552da` → `458f98f`) | Engine Luyện tập thích ứng `1.0–10.0` (`app/common/adaptive.py`, `/practice`), phân loại đề thi & tài liệu bổ trợ, gợi ý ôn tập theo `LearningRule`, bảng điều khiển `/admin/analytics` | **100 / 100 Pass** (`+4` bộ tích hợp `test_sprint3_features.py`) | **20 / 20** ca `UI-01..20` đạt; **5 / 5** `E2E-01..05` đạt | **PASS (96/96 ca S1–S2 giữ nguyên xanh)** |

---

## 2. Bảng Kiểm tra Hồi quy Chi tiết theo Phân hệ (`REG-01 .. REG-28`)

Chú thích kết quả theo mốc: `PASS` = Đã kiểm tra và đạt; `—` = Chưa thuộc phạm vi Sprint tại mốc đó.

### 2.1. Cổng Hạ tầng, Cú pháp & Toàn vẹn CSDL (`CI / DB Gate`)

| Mã kiểm tra | Nội dung kiểm tra hồi quy | Minh chứng tự động / Ca test | Lỗi canh gác | Mốc R1 | Mốc R2 | Mốc R3 |
| --- | --- | --- | :---: | :---: | :---: | :---: |
| `REG-01` | Biên dịch sạch toàn bộ module Python (`python -m py_compile`) và kiểm tra cú pháp toàn bộ tệp JS (`node --check`) không lỗi cú pháp | `.github/workflows/ci.yml` (`12` file `.py` + `7` file `.js`) | `HOTFIX-01` | PASS | PASS | **PASS** |
| `REG-02` | Chốt chặn an toàn `validate_test_database()` từ chối `TRUNCATE` nếu DB khác tên `exam_test`, trùng `DATABASE_URL` hoặc thiếu `ALLOW_TEST_DB_RESET=yes` | `INT-08..11` (`tests/test_deva.py`) | Rủi ro mất DB dev/staging | PASS | PASS | **PASS** |
| `REG-03` | Khởi tạo & nâng/hạ cấp 4 bản Alembic migrations khớp đúng 13 bảng chuẩn ERD, bảo toàn ràng buộc khóa ngoại tổ hợp (`LessonMaterial`, `QuestionLesson`) | `INT-07`, `INT-30` (`test_ac_1_4_...`), `QA-12` | `DEF-07b` | PASS | PASS | **PASS** |
| `REG-04` | Lệnh `flask seed` và `flask import-db` chạy lặp nhiều lần idempotent, đồng bộ sequence khóa chính, rollback nguyên tử khi dữ liệu lỗi và đổi được đáp án đúng | `INT-01..06`, `INT-12`, `QA-11` | `DEF-07a` | PASS | PASS | **PASS** |

### 2.2. Xác thực, Phiên đăng nhập & Phân quyền RBAC (`F-01`)

| Mã kiểm tra | Nội dung kiểm tra hồi quy | Minh chứng tự động / Ca test | Lỗi canh gác | Mốc R1 | Mốc R2 | Mốc R3 |
| --- | --- | --- | :---: | :---: | :---: | :---: |
| `REG-05` | Đăng ký chuẩn hóa email chữ thường, băm mật khẩu Werkzeug, khóa cứng vai trò `student` (chống tự gán `role="admin"`) | `FUNC-26`, `FUNC-55`, `UI-01` | Leo thang đặc quyền | PASS | PASS | **PASS** |
| `REG-06` | Đăng nhập điều hướng đúng vai trò (`student → /account`, `teacher/admin → /admin`); đăng xuất hủy phiên và bảo vệ CSRF (`X-CSRF-Token`) hoạt động trên mọi POST/PUT/DELETE | `FUNC-11`, `FUNC-55`, `UI-02`, `QA-01`, `QA-13` | CSRF bypass | PASS | PASS | **PASS** |
| `REG-07` | Giả mạo `session["role"]` hoặc truyền `session["user_id"]` kiểu `bool`/chuỗi phi số đều bị chặn an toàn (`401`/`403`), không gây lỗi `500` | `FUNC-10` (`test_anonymous_and_forged_role`), `QA-05` | `DEF-03` | PASS | PASS | **PASS** |
| `REG-08` | Ma trận phân quyền RBAC: `Anonymous` (`401`/`302`), `Student` bị chặn `403` trên toàn bộ `/api/admin/*` (kể cả API mới Sprint 3 `/learning-rules`, `/analytics`); chỉ `Admin` đổi được vai trò user | `FUNC-01..09`, `FUNC-53`, `FUNC-57`, `INT-38` | Lộ cổng quản trị | PASS | PASS | **PASS** |

### 2.3. Kho Học liệu, Danh mục Bài học & Đọc PDF Bảo mật (`F-02`)

| Mã kiểm tra | Nội dung kiểm tra hồi quy | Minh chứng tự động / Ca test | Lỗi canh gác | Mốc R1 | Mốc R2 | Mốc R3 |
| --- | --- | --- | :---: | :---: | :---: | :---: |
| `REG-09` | `GET /api/subjects` và `GET /api/lessons` chỉ hiển thị môn hoạt động & bài học `published` (ẩn `draft`/`archived`), trả `400` khi `subject_id` sai kiểu | `FUNC-20..22`, `QA-03` | `DEF-01` | PASS | PASS | **PASS** |
| `REG-10` | Tìm kiếm tiếng Việt không dấu (`unaccent`) kết hợp lọc môn/bài học/độ khó số thập phân `[1, 10]`, phân trang ổn định và escape ký tự `%`, `_` | `FUNC-12..19`, `FUNC-23`, `FUNC-27..33`, `FUNC-56`, `UI-03..05` | `DEF-02`, `HOTFIX-01` | PASS | PASS | **PASS** |
| `REG-11` | Lọc tài liệu theo `lesson_id` khi 1 tài liệu gắn nhiều bài học không gây nhân bản kết quả; khóa môn học cha ẩn tức thời toàn bộ tài liệu và đề thi con | `FUNC-22`, `FUNC-51`, `INT-31`, `HARDEN-01` | `HARDEN-01` | PASS | PASS | **PASS** |
| `REG-12` | Đọc PDF trên `/reading` chỉ cấp Signed URL ngắn hạn cho user đã đăng nhập với học liệu active; chặn path traversal (`../`), sai bucket, open redirect và không rò rỉ `SUPABASE_SECRET_KEY` | `FUNC-34..49`, `UI-AUTO-03..04`, `UI-07`, `INT-13..27` | Rò rỉ khóa & file riêng tư | PASS | PASS | **PASS** |

### 2.4. Quản trị Nội dung CRUD & Phân loại Đề thi (`F-03`, `WBS 3.3`)

| Mã kiểm tra | Nội dung kiểm tra hồi quy | Minh chứng tự động / Ca test | Lỗi canh gác | Mốc R1 | Mốc R2 | Mốc R3 |
| --- | --- | --- | :---: | :---: | :---: | :---: |
| `REG-13` | CRUD Môn học, Bài học và Tài liệu (chuyển đổi sạch giữa `file_url` và cặp `storage_bucket/storage_path`, gắn đa bài học cùng môn) | `FUNC-50`, `FUNC-51`, `INT-13..17`, `UI-17` | Vi phạm `ck_materials_*` | PASS | PASS | **PASS** |
| `REG-14` | CRUD Ngân hàng câu hỏi: bắt buộc đúng 4 đáp án & duy nhất 1 đáp án đúng; sửa nội dung đáp án tại chỗ (in-place) không làm gãy khóa ngoại `AttemptAnswer` của bài thi cũ | `FUNC-24`, `FUNC-52`, `UI-18` | Vỡ FK lịch sử thi | PASS | PASS | **PASS** |
| `REG-15` | CRUD Đề thi: chặn tuyệt đối gắn câu hỏi khác môn (`400`), ẩn đáp án ở API công khai; gắn `topic`, bài học & tài liệu bổ trợ ở Sprint 3 vẫn giữ tương thích hợp đồng API danh sách đề | `FUNC-22`, `FUNC-53`, `INT-36`, `UI-06`, `UI-18`, `QA-06` | `DEF-04` | — | PASS | **PASS** |

### 2.5. Luồng Thi Cố định, Autosave, Chấm điểm & Bảo toàn Lịch sử (`F-04`, `F-05`)

| Mã kiểm tra | Nội dung kiểm tra hồi quy | Minh chứng tự động / Ca test | Lỗi canh gác | Mốc R1 | Mốc R2 | Mốc R3 |
| --- | --- | --- | :---: | :---: | :---: | :---: |
| `REG-16` | Mở đề `/quiz` khởi tạo/khôi phục đúng `Attempt(in_progress)` chính chủ; autosave từng câu, F5 giữ nguyên đáp án & đồng hồ đếm ngược, modal xác nhận nộp bài | `UI-AUTO-02`, `UI-08..11`, `INT-29`, `INT-32` | Reset giờ khi F5 | — | PASS | **PASS** |
| `REG-17` | Mất mạng tạm thời lưu nháp cục bộ và đồng bộ hàng loạt (`batch resync`) chính xác trước khi nộp; khóa cứng mọi chỉnh sửa sau khi nộp hoặc quá giờ (`409`) | `INT-32`, `INT-34` (`test_ac_2_7_...`) | Mất bài làm khi rớt mạng | — | PASS | **PASS** |
| `REG-18` | Tự động thu bài & chấm điểm server-side (hỗ trợ trọng số điểm từng câu) kể cả khi học viên tắt trình duyệt quá hạn; nộp bài lặp nhiều lần vẫn idempotent | `FUNC-25`, `FUNC-54`, `INT-33` (`test_ac_2_4_...`), `QA-08` | `HARDEN-01` | — | PASS | **PASS** |
| `REG-19` | Trang `/quiz/results` & `/history` bảo mật quyền riêng tư giữa các học viên (`404` khi xem bài người khác) và **bảo toàn đủ câu hỏi lịch sử** ngay cả khi giảng viên ẩn/gỡ câu hỏi sau đó | `FUNC-58`, `UI-15`, `QA-09` | `DEF-06` | — | PASS | **PASS** |
| `REG-20` | **Kiểm tra cách ly Sprint 3 → Sprint 2**: Container nội bộ `__ADAPTIVE_ENGINE__` (`is_active=False`) của chế độ luyện tập thích ứng hoàn toàn ẩn khỏi danh mục đề thi cố định `/api/assessments` và không ảnh hưởng `/quiz` | `INT-35` (`test_adaptive_practice_...`) | Nhiễu danh sách đề cố định | — | — | **PASS** |

### 2.6. Luyện tập Thích ứng, Gợi ý Ôn tập `LearningRule` & Thống kê (`F-06`, `F-07`, `F-08` — Sprint 3)

| Mã kiểm tra | Nội dung kiểm tra hồi quy | Minh chứng tự động / Ca test | Lỗi canh gác | Mốc R1 | Mốc R2 | Mốc R3 |
| --- | --- | --- | :---: | :---: | :---: | :---: |
| `REG-21` | Ước lượng năng lực khởi điểm (`5.0/10` hoặc từ lịch sử gần nhất), kẹp biên chặt trong `[1.0, 10.0]` và hiển thị đúng hạng năng lực trên `/practice` | `INT-35`, `UI-12`, `QA-14` | Tràn biên độ khó `<1` hoặc `>10` | — | — | **PASS** |
| `REG-22` | Phiên luyện tập thích ứng tăng độ khó khi trả lời đúng, giảm khi sai, **không lặp câu trong cùng phiên**, tự chốt an toàn khi cạn kho câu (`pool_exhausted`) hoặc kết thúc sớm | `INT-35`, `UI-13..14`, `E2E-03` | Lặp câu hỏi / treo phiên khi hết câu | — | — | **PASS** |
| `REG-23` | Phân tích kết quả theo `LearningRule`: sinh gợi ý tài liệu + bài luyện kèm lý do rõ ràng; xử lý đúng 2 trạng thái biên (`no_review_needed` khi đạt `100%`, `no_matching_content` khi thiếu học liệu); chặn học viên khác xem gợi ý (`404`) | `INT-37`, `UI-16`, `UI-19`, `E2E-04` | Gợi ý sai môn / lộ kết quả cá nhân | — | — | **PASS** |
| `REG-24` | Dashboard `/admin/analytics` & `/api/admin/analytics`: khớp tuyệt đối số lượt bắt đầu/hoàn thành, tỷ lệ hoàn thành, điểm TB, 5 khoảng điểm, độ phủ ngân hàng câu hỏi và bảng câu hỏi/chủ đề sai cao nhất | `INT-38`, `UI-20`, `E2E-05` | Sai lệch mẫu số thống kê | — | — | **PASS** |

---

## 3. Quy trình Chạy Kiểm thử Hồi quy trước khi Merge / Bàn giao

```powershell
# Bước 1: Khởi động PostgreSQL 16 (chứa DB cô lập exam_test)
docker compose up -d db

# Bước 2: Kiểm tra tĩnh cú pháp Python & JavaScript
python -m py_compile app/__init__.py app/admin/routes.py app/admin/read_routes.py app/library/routes.py app/auth/routes.py app/subject_routes.py app/common/decorators.py app/common/model_registry.py app/common/material_storage.py app/common/adaptive.py app/seed/import_excel.py app/seed/import_database_excel.py
node --check js/admin.js js/quiz.js js/account.js js/auth.js js/library.js js/main.js js/practice.js

# Bước 3: Thực thi toàn bộ 100 ca kiểm thử hồi quy tự động trên exam_test
$env:ALLOW_TEST_DB_RESET='yes'
pytest -v --tb=short --durations=10
```

- **Kết luận cổng hồi quy hiện tại**: **24/24 hạng mục hồi quy (`REG-01..REG-24`) đều đạt `PASS`**, đảm bảo bản bàn giao cuối kỳ sau Sprint 3 ổn định trên toàn bộ 8 nhóm chức năng.
