# Biểu đồ UML Use Case — Hệ thống VISE (Adaptive Exam & Learn)

- **Dự án:** VISE — Adaptive Exam and Learn (Nhóm 18 — IT3180)
- **Phạm vi:** 8 phân hệ chức năng (`F-01` .. `F-08`), 22 Use Case (`UC-01` .. `UC-22`) bám sát `docs/requirements/01_BUSINESS_PROBLEM.md`, `docs/172880 - Agile_Project_Plan - Nhóm 18.xlsx` (WBS 0.1–3.8) và mã nguồn Flask hiện tại (`app/`).
- **Danh sách file bàn giao (3 biểu đồ theo checklist `docs/172880_SE_18_Checklist_Template.xlsx` dòng 8):**
  1. [`uc1.drawio`](uc1.drawio) · [`uc1.png`](uc1.png) — Xác thực, Phân quyền & Kho học liệu PDF (`F-01`, `F-02`)
  2. [`uc2.drawio`](uc2.drawio) · [`uc2.png`](uc2.png) — Thi trực tuyến, Kết quả & Luyện tập thích ứng (`F-04` .. `F-07`)
  3. [`uc3.drawio`](uc3.drawio) · [`uc3.png`](uc3.png) — Quản trị nội dung, Phân quyền & Thống kê học tập (`F-03`, `F-07`, `F-08`)

---

## 1. Danh mục Tác nhân (Actors)

### Tác nhân chính (Primary Actors)
| Tác nhân | Vai trò DB (`users.role`) | Kế thừa UML | Mô tả trách nhiệm |
|---|---|---|---|
| **Khách (Visitor)** | *(chưa đăng nhập)* | — | Xem trang chủ, đăng ký tài khoản học viên (`role=student`), duyệt danh mục môn học/bài học/tài liệu/đề thi công khai (không xem được nội dung PDF và không lộ đáp án). |
| **Người dùng (Registered User)** | `student`, `teacher`, `admin` | *(Tác nhân tổng quát)* | Đăng nhập, đăng xuất, xác thực phiên làm việc (`Flask-Login` + `CSRF`). |
| **Học viên (Student)** | `student` | Kế thừa **Người dùng** | Đọc PDF bảo mật qua Signed URL, làm bài thi có đồng hồ & autosave, nộp bài, xem kết quả/lời giải và lịch sử cá nhân, luyện tập thích ứng 1–10, nhận gợi ý ôn tập. |
| **Giảng viên (Teacher)** | `teacher` | Kế thừa **Người dùng** | Toàn quyền quản trị nội dung (Môn học, Bài học, Tài liệu, Câu hỏi, Đề thi, Quy tắc gợi ý `LearningRule`), gắn liên kết Bài học – Nội dung, xem Dashboard & Thống kê phân tích, xem chi tiết bài làm của học viên. |
| **Quản trị viên (Admin)** | `admin` | Kế thừa **Giảng viên** | Kế thừa toàn bộ quyền Giảng viên, cộng thêm quyền duy nhất **thay đổi vai trò người dùng** (`PATCH /api/admin/users/<id>/role`) và **kiểm duyệt / import dữ liệu từ Excel / CLI** (`flask seed`, `flask import-db`). |

### Tác nhân phụ / Hệ thống ngoài (Secondary Actors)
| Tác nhân phụ | Stereotype | Vai trò tương tác |
|---|---|---|
| **Supabase Storage** | `<<system>>` | Lưu trữ file PDF riêng tư (`materials` bucket) và cấp **Signed URL ngắn hạn** theo yêu cầu phía server (`app/common/material_storage.py`). |
| **Bộ định giờ Server** | `<<system>>` | Đối chiếu `start_time + duration_minutes` phía máy chủ để tự động kết thúc và chấm điểm các lượt làm bài quá hạn (`_finalize_expired_user_attempts`, `finalize_all_expired_attempts`). |
| **Excel / CLI Seed** | `<<system>>` | Nạp tài khoản mẫu và import hàng loạt môn học, bài học, tài liệu, câu hỏi, đề thi qua Flask CLI (`app/seed/import_excel.py`, `app/seed/import_database_excel.py`). |

---

## 2. Biểu đồ 1 — Xác thực, Phân quyền & Kho học liệu PDF (`uc1.drawio`)

- **File nguồn chỉnh sửa:** [`docs/diagrams/uc1.drawio`](uc1.drawio)
- **Phân hệ bao phủ:** `F-01` (Tài khoản & Truy cập), `F-02` (Kho học liệu & Đọc PDF), một phần `F-07` (`UC-20a`).

![Biểu đồ Use Case 1: Xác thực, Phân quyền & Kho học liệu PDF](uc1.png)

**Quan hệ UML trọng tâm:**
- `Học viên ──▷ Người dùng`, `Giảng viên ──▷ Người dùng`, `Quản trị viên ──▷ Giảng viên` (*Generalization*).
- `UC-02 ── <<include>> ──> UC-03`: Đăng nhập thiết lập phiên làm việc và điều hướng theo vai trò (`/admin` cho `teacher`/`admin`, `/account` cho `student`).
- `UC-05 ── <<include>> ──> UC-03` và `UC-05 ── <<include>> ──> UC-05a`: Đọc PDF bắt buộc đăng nhập, kiểm tra tài liệu & môn học đang hoạt động (`BR-11`), sau đó server yêu cầu **Supabase Storage** cấp Signed URL ngắn hạn (`BR-10`).
- `UC-20a ── <<extend>> ──> UC-06` và `UC-20a ── <<include>> ──> UC-03`: Người dùng đã đăng nhập có thể xem thêm tài liệu hỗ trợ và chủ đề liên quan của đề thi (`/api/assessments/<id>/resources`).

---

## 3. Biểu đồ 2 — Thi trực tuyến, Kết quả & Luyện tập thích ứng (`uc2.drawio`)

- **File nguồn chỉnh sửa:** [`docs/diagrams/uc2.drawio`](uc2.drawio)
- **Phân hệ bao phủ:** `F-04` (Vòng đời làm bài thi), `F-05` (Kết quả & Lịch sử), `F-06` (Trình độ & Luyện tập thích ứng), `F-07` (Gợi ý ôn tập & Nội dung liên quan).

![Biểu đồ Use Case 2: Thi trực tuyến, Kết quả & Luyện tập thích ứng](uc2.png)

**Quan hệ UML trọng tâm:**
- `UC-13 ── <<extend>> ──> UC-12`: Trong lúc làm bài, hệ thống tự động lưu đáp án về server (`POST /api/attempts/<id>/answers`) để có thể tiếp tục sau khi tải lại trang (`BR-08`).
- `UC-14 ── <<extend>> ──> UC-12` và `UC-14 ── <<include>> ──> UC-15`: Khi quá thời hạn server (`Bộ định giờ Server`), hệ thống tự động đóng phiên và chấm điểm một lần duy nhất (`BR-07`, `BR-08`).
- `UC-16 ── <<extend>> ──> UC-17`: Từ trang lịch sử làm bài (`/history`), học viên có thể mở lại kết quả chi tiết kèm lời giải từng câu; Giảng viên/Admin cũng xem được kết quả chi tiết của học viên khi review.
- `UC-21 ── <<extend>> ──> UC-16` và `UC-20b ── <<extend>> ──> UC-21`: Sau khi hoàn thành bài thi/luyện tập, hệ thống phân tích chủ đề yếu và đưa ra gợi ý ôn tập kèm lý do (`BR-14`), dẫn trực tiếp sang tài liệu PDF và chủ đề liên quan.
- `UC-19 ── <<include>> ──> UC-18`: Mỗi bước trong phiên luyện tập thích ứng đều ước lượng và cập nhật mức năng lực (thang 1–10) để chọn câu hỏi kế tiếp không trùng lặp và có fallback khi cạn ngân hàng câu hỏi (`BR-13`).

---

## 4. Biểu đồ 3 — Quản trị nội dung, Phân quyền & Thống kê học tập (`uc3.drawio`)

- **File nguồn chỉnh sửa:** [`docs/diagrams/uc3.drawio`](uc3.drawio)
- **Phân hệ bao phủ:** `F-03` (Quản trị nội dung & Chất lượng), `F-07` (`UC-20c` Cấu hình LearningRule), `F-08` (Thống kê phân tích học tập), `F-01` (`UC-03a` Phân quyền người dùng).

![Biểu đồ Use Case 3: Quản trị nội dung, Phân quyền & Thống kê học tập](uc3.png)

**Quan hệ UML trọng tâm:**
- `Quản trị viên ──▷ Giảng viên` (*Generalization*): Admin kế thừa toàn bộ chức năng CRUD nội dung & xem thống kê (`MANAGER_ROLES = ["admin", "teacher"]`), đồng thời có riêng 2 chức năng: **Quản lý & phân quyền vai trò người dùng** (`UC-03a`, `@role_required(["admin"])`) và **Kiểm duyệt & Import dữ liệu từ Excel / Seed CLI** (`UC-11`).
- `UC-10 ── <<extend>> ──> UC-07 / UC-08 / UC-09`: Khi tạo hoặc cập nhật Tài liệu, Câu hỏi, Đề thi, Giảng viên/Admin có thể gán liên kết Bài học (`lesson_materials`, `question_lessons`) và tài liệu/chủ đề hỗ trợ cùng môn học (`BR-06`).
- `UC-20c / UC-22 / UC-03a ── <<include>> ──> UC-03`: Mọi thao tác quản trị và xem thống kê đều qua kiểm tra quyền server-side (`@staff_required` / `@role_required`) và bảo vệ CSRF (`BR-02`).

---

## 5. Bảng truy vết Use Case ↔ Mã nguồn Flask ↔ WBS

| Mã UC | Tên Use Case | Biểu đồ | Phân hệ | WBS | Route / Mã nguồn thực tế trong `app/` |
|---|---|---|---|---|---|
| **UC-01** | Đăng ký tài khoản học viên | `uc1` | F-01 | 1.6 | `GET /register`, `POST /api/auth/register` (`app/auth/routes.py`) |
| **UC-02** | Đăng nhập & Đăng xuất | `uc1` | F-01 | 1.6 | `GET /login`, `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me` |
| **UC-03** | Xác thực phiên & Kiểm tra phân quyền (RBAC/CSRF) | `uc1`, `uc3` | F-01 | 1.6, 1.8 | `GET /api/csrf`, `app/common/decorators.py`, `app/common/read_access.py`, `app/common/csrf.py` |
| **UC-03a** | Quản lý & Phân quyền vai trò người dùng | `uc3` | F-01 | 1.8 | `GET /api/admin/users`, `PATCH /api/admin/users/<id>/role` (`app/admin/routes.py`) |
| **UC-04** | Tìm kiếm & lọc Môn học, Bài học, Tài liệu | `uc1` | F-02 | 1.7 | `GET /account`, `GET /api/subjects`, `GET /api/lessons`, `GET /api/materials`, `GET /api/materials/<id>` |
| **UC-05** | Đọc tài liệu PDF bảo mật (kèm `UC-05a` Signed URL) | `uc1` | F-02 | 1.7, 1.9 | `GET /reading`, `GET /api/materials/<id>/file` (`app/common/material_storage.py`) |
| **UC-06** | Tìm kiếm & Xem thông tin Đề thi | `uc1` | F-02 | 1.7, 3.3 | `GET /api/assessments`, `GET /api/assessments/<id>` (`app/library/routes.py`) |
| **UC-07 / 07a** | Quản lý Môn học, Bài học & Kho tài liệu PDF | `uc3` | F-03 | 1.8 | `/api/admin/subjects*`, `/api/admin/lessons*`, `/api/admin/materials*` |
| **UC-08** | Quản lý Ngân hàng câu hỏi (4 đáp án, độ khó 1–10) | `uc3` | F-03 | 1.8, 2.6 | `/api/admin/questions*` (`app/admin/routes.py`, `app/admin/read_routes.py`) |
| **UC-09** | Quản lý Đề thi (CRUD, câu hỏi, điểm, ẩn/hiện) | `uc3` | F-03 | 1.8, 2.6 | `/api/admin/assessments*` (`app/admin/routes.py`, `app/admin/read_routes.py`) |
| **UC-10** | Gán liên kết Bài học – Tài liệu / Câu hỏi / Đề thi | `uc3` | F-03 | 1.8, 3.3 | `_sync_material_lessons`, `_sync_question_lessons`, `sync_assessment_links` |
| **UC-11** | Kiểm duyệt & Import dữ liệu từ Excel / Seed CLI | `uc3` | F-03 | 0.4, 2.6 | `flask seed`, `flask import-db`, `flask clean-db` (`app/seed/`) |
| **UC-12** | Bắt đầu / Tiếp tục làm bài thi | `uc2` | F-04 | 2.1, 2.3 | `GET /quiz?id=...` (`app/library/routes.py::quiz_page`) |
| **UC-13** | Tự động lưu đáp án (Autosave) | `uc2` | F-04 | 2.3 | `POST /api/attempts/<id>/answers` |
| **UC-14** | Giám sát thời hạn & Tự động nộp khi hết giờ | `uc2` | F-04 | 2.3, 2.4 | `_attempt_deadline`, `_finalize_expired_user_attempts`, `finalize_all_expired_attempts` |
| **UC-15** | Nộp bài & Chấm điểm phía máy chủ | `uc2` | F-04 | 2.4 | `POST /quiz`, `POST /api/attempts/<id>/submit`, `_grade_and_finalize_attempt` |
| **UC-16** | Xem kết quả chi tiết & Lời giải từng câu | `uc2` | F-05 | 2.5 | `GET /quiz/results?attempt_id=...` |
| **UC-17** | Xem lịch sử làm bài & Thống kê cá nhân | `uc2` | F-05 | 2.5 | `GET /history`, `GET /api/attempts`, `GET /api/attempts/summary` |
| **UC-18** | Ước lượng & Cập nhật trình độ năng lực (1–10) | `uc2` | F-06 | 3.1 | `GET /api/practice/profile`, `estimate_user_level`, `update_adaptive_level` (`app/common/adaptive.py`) |
| **UC-19** | Luyện tập thích ứng theo trình độ | `uc2` | F-06 | 3.2 | `GET /practice`, `POST /api/practice/start`, `/api/practice/<id>/answer`, `/api/practice/<id>/finish` |
| **UC-20** | Tài liệu hỗ trợ, Chủ đề liên quan & Quy tắc gợi ý | `uc1`, `uc2`, `uc3` | F-07 | 3.3, 3.4 | `GET /api/assessments/<id>/resources`, `/api/admin/learning-rules*` |
| **UC-21** | Nhận gợi ý ôn tập cá nhân hóa | `uc2` | F-07 | 3.4 | `GET /api/recommendations`, `GET /api/attempts/<id>/recommendations` |
| **UC-22** | Xem Dashboard & Thống kê phân tích học tập | `uc3` | F-08 | 3.5 | `GET /admin`, `GET /admin/analytics`, `GET /api/admin/overview`, `/api/admin/analytics`, `/api/admin/attempts` |
