# Kế hoạch & Quy chuẩn Kiểm thử (Test Plan) — Adaptive Exam and Learn (VISE)

> **Ánh xạ Checklist:** Dòng **16 — Test plan** (Mục 8: Test)  
> **Dự án:** Adaptive Exam and Learn (VISE) — Nhóm 18 (Học phần IT3180 / 172880)  
> **Repository:** `https://github.com/ngocmink/Adaptive_Exam_and_Learn`  
> **Phiên bản cơ sở kiểm chứng (Baseline):** Nhánh `main`, commit `2d552da` (`2026-12-06` — Hoàn thiện Sprint 3)  
> **Ngày cập nhật:** 06/12/2026

---

## 1. Mục tiêu & Phạm vi kiểm thử

### 1.1. Mục tiêu
Đảm bảo nền tảng **Adaptive Exam and Learn (VISE)** đáp ứng đầy đủ các yêu cầu nghiệp vụ, độ tin cậy dữ liệu, phân quyền bảo mật (RBAC, CSRF, Signed URL) và tiêu chí nghiệm thu của toàn bộ **Sprint 1 (Foundation)**, **Sprint 2 (Core Flow người học)** và **Sprint 3 (Học thích ứng, Gợi ý ôn tập & Thống kê quản trị)**.

### 1.2. Phạm vi theo Sprint (đối chiếu `docs/172880 - Agile_Project_Plan - Nhóm 18.xlsx`)

| Giai đoạn | WBS | Phân hệ / Tính năng | Trạng thái hiện tại (commit `2d552da`) |
|---|---|---|---|
| **Sprint 1** | 1.4 – 1.9 | ERD 13 bảng & Alembic migrations, CI/Deploy skeleton, Đăng ký/Đăng nhập/CSRF/RBAC, Kho tài liệu & lọc theo môn/bài học/độ khó, Đọc PDF bảo mật Supabase Signed URL, Quản trị CRUD (Môn, Bài học, Tài liệu, Câu hỏi, Đề thi, Vai trò người dùng) | **Hoàn thành & Đã kiểm thử đạt 100%** |
| **Sprint 2** | 2.1 – 2.7 | UX làm bài (tự lưu, mất mạng, xác nhận nộp, hết giờ), Làm bài & tải lại giữ trạng thái, Chấm điểm server-side (hỗ trợ trọng số), Tự nộp khi hết giờ/đóng tab, Nộp lặp idempotent, Xem kết quả & lời giải, Bảo mật riêng tư bài làm, Lịch sử làm bài | **Hoàn thành & Đã kiểm thử đạt 100%** |
| **Sprint 3** | 3.1 – 3.5 | Ước lượng trình độ (`US-21`), Luyện tập thích ứng theo trình độ (`US-22` — `/practice`, `app/common/adaptive.py`), Phân loại đề thi & tài liệu bổ trợ (`US-20` — `/api/assessments/<id>/resources`), Phân tích kết quả & gợi ý ôn tập từ `LearningRule` (`US-23`), Trang Thống kê nâng cao & tỷ lệ sai theo câu hỏi/chủ đề (`US-24` — `/admin/analytics`, `/api/admin/analytics`) | **Hoàn thành & Đã kiểm thử đạt 100% (`test_sprint3_features.py` 4/4 + `QA-13..15`)** |

---

## 2. Chiến lược & Kiến trúc kiểm thử

Hệ thống áp dụng chiến lược **kiểm thử kết hợp tự động hóa (CI + Pytest) và đặc tả nghiệm thu thủ công**:

| Tầng kiểm thử | Công cụ / Tài liệu | Phạm vi & Số lượng |
|---|---|---|
| **1. Kiểm tra tĩnh & Cú pháp (CI Gate)** | `python -m py_compile`, `node --check` (`.github/workflows/ci.yml`) | **12 module Python** (gồm `adaptive.py`) + **7 file JS** (gồm `practice.js`) (`19/19 PASS`) |
| **2. Kiểm thử tự động Pytest (Functional + UI + Integration)** | `pytest 9.2.0` + Flask `test_client()` + PostgreSQL 16 thật (`exam_test`) | **5 file test**, **60 hàm `def test_*`**, mở rộng `@pytest.mark.parametrize` thành **100 ca độc lập**: **59** Functional, **4** UI/Template, **37** Integration (`100/100 PASS`) |
| **3. Kiểm chứng QA trực tiếp (Live Verification)** | Script xác minh trên `exam_test` bật `WTF_CSRF_ENABLED=True` & Alembic | **14 hạng mục xác minh** (CSRF S1–S3, chống leo thang vai trò, hồi quy 6 lỗi `6cc3e2a`, biên kẹp trình độ `[1.0, 10.0]`, bảo vệ `LearningRule`, RBAC Sprint 3, trọng số, bảo toàn lịch sử, `import-db` lặp, `downgrade`/`upgrade`) + 1 ghi nhận chính sách (`OBS-01`) |
| **4. Đặc tả kiểm thử thủ công & Nghiệm thu (Traceability)** | `tests/cases/*.md` (kế thừa bộ truy vết 8 Chức năng · 22 UC · 25 US · 105 AC) | **55 ca nghiệm thu** (`TC-01..TC-55`: **53 Pass**, 1 Partial `TC-30`, 1 Governance `TC-55`), **28 ca UI/Route** (`UI-01..UI-28`), **15 hạng mục tích hợp** (`INT-01..INT-15`), **6 kịch bản E2E** (`E2E-01..E2E-06`), **4 nguồn dữ liệu mẫu** |

---

## 3. Môi trường kiểm thử & Cơ chế bảo vệ cô lập CSDL

### 3.1. Cấu hình môi trường chuẩn
- **Hệ điều hành / Runtime:** Windows 11 (local QA) & Ubuntu Latest (GitHub Actions CI); Python `3.12`/`3.13`, Node.js `v24.19.0`.
- **Cơ sở dữ liệu:** PostgreSQL `16-alpine` (Docker Compose `docker-compose.yml`), bắt buộc kích hoạt 2 extension `unaccent` và `pg_trgm`.
- **Schema & Migration:** 4 phiên bản Alembic (`8c3d02867120` → `20261114_01` → `20261115_01` → `20261116_01`), gồm **13 bảng chuẩn ERD**: `users`, `subjects`, `lessons`, `materials`, `lesson_materials`, `questions`, `question_options`, `question_lessons`, `assessments`, `assessment_questions`, `attempts`, `attempt_answers`, `learning_rules`.
- **Lưu trữ PDF:** Supabase Storage private bucket `materials` (mocked trong Pytest bằng `unittest.mock.Mock`, không gọi mạng ngoài hoặc rò rỉ khóa bí mật).

### 3.2. Cơ chế chống xóa nhầm CSDL (`validate_test_database` trong `tests/conftest.py`)
Trước mỗi phiên và trước mỗi ca kiểm thử (`TRUNCATE ... RESTART IDENTITY CASCADE`), hệ thống thực thi 5 lớp kiểm tra an toàn bắt buộc:
1. Yêu cầu khai báo tường minh cả `TEST_DATABASE_URL` và `DATABASE_URL`.
2. Backend phải là `postgresql` và tên database **bắt buộc** là `exam_test`.
3. Cặp `(host, port, database)` của `TEST_DATABASE_URL` và `DATABASE_URL` phải **khác nhau hoàn toàn**.
4. `DATABASE_URL` tuyệt đối không được trỏ vào `exam_test`.
5. Phải đặt biến môi trường `ALLOW_TEST_DB_RESET=yes` và kiểm tra trực tiếp `SELECT current_database() == 'exam_test'` trên kết nối sống trước khi `TRUNCATE`.

---

## 4. Ma trận phân quyền RBAC

Hệ thống tải vai trò trực tiếp từ bảng `users` trong PostgreSQL cho mọi request (`app/common/decorators.py::get_current_user`, `app/common/read_access.py::staff_required`), **tuyệt đối không tin cậy** `session["role"]` từ phía client.

| Nhóm chức năng / Endpoint | Anonymous (Chưa đăng nhập) | `student` (Học viên) | `teacher` (Giảng viên) | `admin` (Quản trị viên) |
|---|---|---|---|---|
| Trang công khai (`/`, `/login`, `/register`, `/health`, `/api/csrf`) | **200 OK** | **200 OK** | **200 OK** | **200 OK** |
| Đăng ký (`POST /api/auth/register`) | **201** (luôn gán `student`) | **201** (luôn gán `student`) | **201** | **201** |
| Đăng nhập / Đăng xuất (`/api/auth/login`, `/api/auth/logout`) | **200** / **401** (sai MK) | **200** (chuyển `/account`) | **200** (chuyển `/admin`) | **200** (chuyển `/admin`) |
| Thông tin phiên (`GET /api/auth/me`) | **401** | **200** | **200** | **200** |
| Danh mục công khai (`/api/subjects`, `/api/lessons`, `/api/materials`, `/api/assessments` — chỉ bản ghi active/published, không lộ đáp án) | **200** | **200** | **200** | **200** |
| Không gian học viên (`/account`, `/history`, `/reading`, `/quiz`) | **302 → `/login`** | **200** | **200** | **200** |
| Đọc file PDF bảo mật (`GET /api/materials/<id>/file`) | **401** (`no-store`, không ký URL) | **302** (Signed URL 1h / static PDF) | **302** | **302** |
| Lưu bài & Nộp bài (`/api/attempts/<id>/answers`, `/submit`) | **401** | **200** (chỉ bài của chính mình; bài người khác **404**) | **200** (bài của chính mình; bài người khác **404**) | **200** (bài của chính mình; bài người khác **404**) |
| Xem kết quả (`GET /quiz/results?attempt_id=<id>`) | **302 → `/login`** | **200** (chỉ bài đã nộp của mình; đang làm **302 → `/quiz`**; bài người khác **404**) | **200** (xem được bài đã nộp của học viên) | **200** (xem được bài đã nộp của học viên) |
| Cổng quản trị HTML (`GET /admin`) | **302 → `/login`** | **302 → `/account`** | **200 OK** | **200 OK** |
| API Đọc & Thống kê quản trị (`GET /api/admin/*`) | **401** | **403 Forbidden** | **200 OK** | **200 OK** |
| API CRUD nội dung (`POST/PUT/PATCH/DELETE /api/admin/{subjects,lessons,materials,questions,assessments}`) | **401** | **403 Forbidden** | **200 / 201 OK** | **200 / 201 OK** |
| Đổi vai trò người dùng (`PATCH /api/admin/users/<id>/role`) | **401** | **403 Forbidden** | **403 Forbidden** | **200 OK** (tự đổi vai trò mình → **400**) |

---

## 5. Danh mục 69 Route & API Endpoint (Feature Inventory — Sprint 1–3)

| Phân hệ | Số lượng | Danh sách Route / Endpoint | File mã nguồn |
|---|---|---|---|
| **Core & Static** | 3 | `GET /`, `GET /static/<path:filename>` (chặn `..` & giới hạn 6 thư mục), `GET /health` | `app/__init__.py` |
| **Auth & CSRF** | 7 | `GET /login`, `GET /register`, `GET /api/csrf`, `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me` | `app/auth/routes.py` |
| **Subjects & Lessons** | 2 | `GET /api/subjects`, `GET /api/lessons` | `app/subject_routes.py` |
| **Learner Pages** | 6 | `GET /account`, `GET /history`, **`GET /practice` (S3)**, `GET /reading`, `GET\|POST /quiz`, `GET /quiz/results` | `app/library/routes.py` |
| **Library, Exam & Adaptive API** | 16 | `GET /api/materials[/<id>[/file]]`, `/api/assessments[/<id>[/resources]]`, `/api/attempts[/summary]`, `/api/attempts/<id>/recommendations`, `/api/recommendations`, `/api/practice/profile`; `POST /api/attempts/<id>/{answers,submit}`, `/api/practice/{start,<id>/answer,<id>/finish}` | `app/library/routes.py` |
| **Admin Read & Analytics API** | 12 | `GET /api/admin/{overview,subjects,lessons,questions,questions/<id>,materials,assessments,assessments/<id>,attempts,users,learning-rules,analytics}` | `app/admin/read_routes.py` |
| **Admin Pages & Write API** | 23 | `GET /admin`, **`GET /admin/analytics` (S3)**; Subjects (3), Lessons (3), Materials (4), Questions (4), Assessments (3), Users role (1), **Learning Rules (`POST`, `PUT`, `DELETE` — S3)** | `app/admin/routes.py` |
| **Tổng cộng** | **69** | **11 trang HTML + 1 route static + 57 REST API endpoints** | 6 module Flask + `adaptive.py` |

---

## 6. Tiêu chí đầu vào / đầu ra (Entry & Exit Criteria)

### Tiêu chí đầu vào (Entry Criteria)
- Mã nguồn vượt qua kiểm tra cú pháp (`py_compile` & `node --check`) và migration `flask db upgrade` chạy sạch trên PostgreSQL 16 trống.
- CSDL kiểm thử cô lập `exam_test` đã bật `unaccent`, `pg_trgm` và thiết lập `ALLOW_TEST_DB_RESET=yes`.

### Tiêu chí đầu ra (Exit Criteria — Nghiệm thu Sprint 1–2)
- **100%** ca kiểm thử tự động Pytest (`96/96`) đạt `PASSED`, không có ca nào bị bỏ qua (`skipped`) hoặc lỗi (`failed`).
- **0 lỗi Critical / High** còn mở trên toàn bộ luồng cốt lõi (Đăng nhập/CSRF/RBAC, Kho tài liệu/PDF, Quản trị CRUD, Thi/Auto-save/Chấm điểm/Hết giờ/Lịch sử).
- Mọi lỗi phát hiện trong quá trình QA (`DEF-01..04, DEF-06, DEF-07`) đã được vá, tái kiểm thử trên commit chốt (`6cc3e2a`) và lưu bằng chứng đầy đủ tại `tests/report/evidence/`.
- Các hạng mục chưa triển khai của Sprint 3 (`US-20..US-24`, quyết định `D-01..D-07`) được ghi nhận trung thực là `Partial` / `Blocked`.

---

## 7. Cấu trúc thư mục kiểm thử (`tests/`)

```text
tests/
├── README.md                              # Kế hoạch kiểm thử, RBAC, 55 route (Checklist dòng 16)
├── conftest.py                            # Fixtures cô lập exam_test & guard chống reset nhầm DB
├── test_deva.py                           # 45 ca Pytest (23 hàm): DB, RBAC, Filter, Seed/Import
├── test_material_storage.py               # 34 ca Pytest (16 hàm): Supabase Signed URL & bảo mật
├── test_admin_and_exam.py                 # 7 ca Pytest (7 hàm): Admin CRUD, Analytics & Exam flow
├── test_sprint_acceptance_criteria.py     # 10 ca Pytest (10 hàm): Tiêu chí nghiệm thu Sprint 1-2
├── cases/                                 # Bộ đặc tả kiểm thử chi tiết (Checklist dòng 17-21)
│   ├── functional-test-cases.md           # Dòng 17: Functional & RBAC test cases
│   ├── ui-test-cases.md                   # Dòng 18: UI & Route test cases (12 templates, 6 JS)
│   ├── integration-test-cases.md          # Dòng 19: Integration test cases (DB, Storage, Import, CI)
│   ├── test-scenarios.md                  # Dòng 20: 5 kịch bản End-to-End (E2E-01..E2E-05)
│   └── test-data.md                       # Dòng 21: 4 nguồn dữ liệu mẫu & 11 fixture chuẩn
└── report/                                # Bộ báo cáo kiểm thử (Checklist dòng 22-26)
    ├── README.md                          # Dòng 22: Báo cáo kiểm thử tổng hợp
    ├── test-execution.md                  # Dòng 23: Báo cáo thực thi chi tiết theo phân hệ
    ├── bug-report.md                      # Dòng 24: Báo cáo lỗi & Ghi nhận kỹ thuật
    ├── regression-checklist.md            # Dòng 26: Danh mục kiểm thử hồi quy
    └── evidence/                          # Dòng 25: Bằng chứng (log Pytest, QA, syntax & 8 ảnh PNG)
```

---

## 8. Lệnh chạy nhanh

```powershell
# 1. Khởi động PostgreSQL 16 cục bộ
docker compose up -d db

# 2. Chạy toàn bộ bộ kiểm thử Pytest (96 ca)
$env:ALLOW_TEST_DB_RESET='yes'
pytest -v --tb=short

# 3. Kiểm tra cú pháp Python & JavaScript theo CI
python -m py_compile app/__init__.py app/admin/routes.py app/admin/read_routes.py app/library/routes.py app/auth/routes.py app/subject_routes.py app/common/decorators.py app/common/model_registry.py app/common/material_storage.py app/seed/import_excel.py app/seed/import_database_excel.py
node --check js/admin.js js/quiz.js js/account.js js/auth.js js/library.js js/main.js
```
