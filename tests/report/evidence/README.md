# Bằng chứng kiểm thử (Test Evidence) — Adaptive Exam and Learn (VISE)

> **Ánh xạ Checklist:** Dòng **25 — Evidence** (Mục 9: Báo cáo kiểm thử)  
> **Commit kiểm chứng:** `2d552da` (`2d552dae14759f9365f03d4ced81d562eeb02daf` — Hoàn thiện Sprint 3)  
> **Ngày thực thi:** 06/12/2026  
> **Môi trường:** Windows 11 · Python 3.13.12 · Pytest 9.2.0 · Node.js v24.19.0 · PostgreSQL 16-alpine (`exam_test` cô lập tại `127.0.0.1:55433`)

---

## 1. Quy ước bảo mật bằng chứng (Redaction Policy)

- Toàn bộ quá trình chạy kiểm thử và chụp ảnh bằng chứng được thực thi trên cơ sở dữ liệu cô lập `exam_test` (tách biệt hoàn toàn với `DATABASE_URL` môi trường staging Render theo cơ chế bảo vệ `validate_test_database()` trong `tests/conftest.py`).
- **Không** chứa mật khẩu thật, `SECRET_KEY`, `SUPABASE_SECRET_KEY`, `signedURL` token thật hay dữ liệu định danh cá nhân (PII) thật trong bất kỳ file log hay ảnh chụp nào.
- Mọi tài khoản hiển thị trên ảnh (`Nguyễn Văn Minh (Demo)`, `Quản trị viên VISE`) đều được sinh từ dữ liệu mẫu tổng hợp (`seed_demo()`).

---

## 2. Danh mục 3 file log kiểm thử nguyên bản (Commit `2d552da`)

| STT | File log | Nội dung | Kết quả |
|---|---|---|---|
| 1 | [`pytest-full-run.log`](pytest-full-run.log) | Nhật ký nguyên bản thực thi `$env:ALLOW_TEST_DB_RESET='yes'; pytest -v --tb=short --durations=10` trên **5 bộ test** (`test_deva.py`, `test_material_storage.py`, `test_admin_and_exam.py`, `test_sprint_acceptance_criteria.py` và bộ mới Sprint 3 **`test_sprint3_features.py`**). | **100/100 PASSED (100%)** trong `61.50s` |
| 2 | [`qa-verification-run.log`](qa-verification-run.log) | Nhật ký xác minh trực tiếp **14 hạng mục QA** (bật `WTF_CSRF_ENABLED=True` cho cả Auth & Sprint 3 `/api/practice/start`, chống leo thang quyền đăng ký, tái kiểm thử toàn bộ bản vá `6cc3e2a`, kiểm tra biên kẹp trình độ thích ứng `[1.0, 10.0]`, chặn tiền tố nội bộ `__assessment_` trong `LearningRule`, RBAC `403` cho học viên tại `/api/admin/analytics` & `/api/admin/learning-rules`, chấm điểm trọng số `50.0%`, bảo toàn lịch sử khi ẩn câu hỏi, import lặp đổi đáp án đúng, và Alembic `downgrade`/`upgrade`). | **14/14 PASS** + 1 ghi nhận chính sách (`OBS-01`: đề thi 0 câu chờ `D-02`) |
| 3 | [`syntax-check.log`](syntax-check.log) | Nhật ký kiểm tra cú pháp **12 module Python** (`python -m py_compile`, gồm cả `app/common/adaptive.py`) và **7 file JavaScript** (`node --check`, gồm cả `js/practice.js`). | **19/19 PASS** (exit code 0) |

---

## 3. Danh mục 10 hình ảnh bằng chứng

### 3.1. Tổng quan thực thi tự động & Terminal Capture (Sprint 1–3)

| Hình ảnh | Mô tả |
|---|---|
| [`pytest-summary-report.png`](pytest-summary-report.png) | Dashboard trực quan hóa kết quả **100/100 ca Pytest** (5 file), **14/14 QA Verification**, **8/8 lỗi đã khắc phục** và độ phủ **53/55 ca nghiệm thu `TC-01..TC-55` PASS**. |
| [`pytest-terminal-capture.png`](pytest-terminal-capture.png) | Ảnh chụp kết quả chạy `pytest -v` (`100 passed in 61.50s`), kiểm chứng QA Sprint 1–3 và kiểm tra cú pháp `19/19 PASS` tại commit `2d552da`. |

![Dashboard tổng hợp kết quả kiểm thử Sprint 1-3](pytest-summary-report.png)

![Terminal capture kết quả Pytest 100/100 và QA Verification](pytest-terminal-capture.png)

### 3.2. Ảnh chụp 8 màn hình giao diện thực tế (Chrome Headless 1440px, Flask trên `exam_test`)

| STT | File ảnh | Route / Vai trò | Sprint | Nội dung xác minh |
|---|---|---|---|---|
| 1 | [`ui-login.png`](ui-login.png) | `GET /login` (Anonymous) | S1 | Giao diện đăng nhập, form email/mật khẩu, nút điều hướng đăng ký. |
| 2 | [`ui-account.png`](ui-account.png) | `GET /account` (Student) | S1 | Không gian học tập, thanh điều hướng kho tài liệu, luyện tập & lịch sử làm bài. |
| 3 | [`ui-quiz.png`](ui-quiz.png) | `GET /quiz?id=1` (Student) | S2 | Màn hình thi cố định: công thức MathJax, đồng hồ đếm ngược, trạng thái `✓ Đã lưu tự động`, điều hướng câu hỏi. |
| 4 | [`ui-results.png`](ui-results.png) | `GET /quiz/results?attempt_id=1` (Student) | S2 + **S3** | Trang kết quả bài thi (`66.7/100`, `ĐẠT YÊU CẦU`, 5 chỉ số) **kèm khối phân tích chủ đề yếu & gợi ý ôn tập theo `LearningRule` (WBS 3.4)**. |
| 5 | [`ui-history.png`](ui-history.png) | `GET /history` (Student) | S2 | Trang lịch sử làm bài: 4 KPI tổng hợp, bộ lọc, nút `Tiếp tục làm` và `Xem lại bài làm`. |
| 6 | [`ui-practice.png`](ui-practice.png) | `GET /practice?subject_id=1` (Student) | **S3 (Mới)** | Màn hình **Luyện tập thích ứng theo trình độ** (WBS 3.1–3.2): hồ sơ trình độ hiện tại (`5.0/10`), chọn môn/bài học/chủ đề/số câu mục tiêu và bắt đầu phiên thích ứng. |
| 7 | [`ui-admin.png`](ui-admin.png) | `GET /admin` (Admin) | S1 + S2 | Cổng quản trị `VISE ADMIN`: 4 thẻ KPI, biểu đồ 7 ngày (Chart.js), biểu đồ tròn phân bố kết quả và quản lý nội dung. |
| 8 | [`ui-admin-analytics.png`](ui-admin-analytics.png) | `GET /admin/analytics` (Admin) | **S3 (Mới)** | Trang **Thống kê học tập & Ngân hàng câu hỏi** (WBS 3.5): lượt bắt đầu/hoàn thành, tỷ lệ hoàn thành (`completion_rate`), phân bố điểm 5 khoảng, mức độ sử dụng ngân hàng câu hỏi, bảng câu hỏi & chủ đề có tỷ lệ sai cao nhất. |

#### Minh họa màn hình Sprint 3 & Cốt lõi

![Giao diện Luyện tập thích ứng Sprint 3](ui-practice.png)
![Giao diện Kết quả bài thi kèm Gợi ý ôn tập LearningRule Sprint 3](ui-results.png)
![Giao diện Thống kê nâng cao Admin Analytics Sprint 3](ui-admin-analytics.png)
![Giao diện Làm bài thi cố định](ui-quiz.png)
![Giao diện Cổng quản trị VISE Admin](ui-admin.png)

---

## 4. Hướng dẫn tái lập bằng chứng (Reproducibility)

```powershell
# 1. Khởi động PostgreSQL 16 cục bộ (chỉ tác động DB exam_test)
docker compose up -d db

# 2. Chạy kiểm tra cú pháp toàn bộ Python & JavaScript (19/19)
python -m py_compile app/__init__.py app/admin/routes.py app/admin/read_routes.py app/library/routes.py app/auth/routes.py app/subject_routes.py app/common/decorators.py app/common/model_registry.py app/common/material_storage.py app/common/adaptive.py app/seed/import_excel.py app/seed/import_database_excel.py
node --check js/admin.js js/quiz.js js/account.js js/auth.js js/library.js js/main.js js/practice.js

# 3. Chạy toàn bộ 100 ca kiểm thử tự động Pytest (Sprint 1-3)
$env:ALLOW_TEST_DB_RESET='yes'
pytest -v --tb=short --durations=10
```
