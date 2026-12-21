# Biên bản Thực thi Kiểm thử (Test Execution Report) — Hệ thống VISE

- **Mã học phần / Nhóm**: `172880` — Nhóm 18
- **Dự án**: Adaptive Exam and Learn (`VISE`)
- **Ánh xạ Checklist**: Dòng **23 — Test execution report** (Mục 9: Báo cáo kiểm thử)
- **Ngày thực thi đợt chốt**: `14/12/2026 19:10:40 +07:00`
- **Commit SHA kiểm chứng**: `458f98fff0ae7f979c5d61773cd5b388d1831af6` (`458f98f` trên nhánh `main`, kế thừa bản hoàn thiện Sprint 3 `2d552da` và bản vá QA `6cc3e2a`)
- **Nhật ký log nguyên bản**: `evidence/pytest-full-run.log` *(lưu cục bộ, không đẩy lên Git)* · Hồ sơ hình ảnh & minh chứng: [EVIDENCE.md](EVIDENCE.md)

---

## 1. Thông tin Môi trường Thực thi (Test Execution Environment)

| Thành phần | Môi trường Kiểm thử Cục bộ (Local QA Run) | Môi trường CI Tự động (`.github/workflows/ci.yml`) |
| --- | --- | --- |
| **Hệ điều hành** | Windows 11 (`win32`) | `ubuntu-latest` (GitHub-hosted Runner) |
| **Python & Test Runner** | Python `3.13.12` · `pytest 9.2.0` · `pluggy 1.7.0` | Python `3.12` (`actions/setup-python@v5`) · `pytest` |
| **JavaScript Runtime** | Node.js `v24.19.0` (`node --check`) | Node.js (`node --check`) |
| **Cơ sở dữ liệu kiểm thử** | PostgreSQL `16-alpine` (Docker port `55433`, DB cô lập `exam_test`) | Service `postgres:16-alpine` (port `5432`, DB cô lập `exam_test`) |
| **Extensions & Schema** | `unaccent`, `pg_trgm` · Alembic head `20261116_01` (**13 bảng ERD**) | `unaccent`, `pg_trgm` · `flask db upgrade` (**13 bảng ERD**) |
| **Cơ chế an toàn dữ liệu** | `validate_test_database()` + `ALLOW_TEST_DB_RESET=yes` (`TRUNCATE ... RESTART IDENTITY CASCADE` trước mỗi ca) | DB ephemeral tạo mới hoàn toàn trên mỗi workflow run |
| **Trình duyệt kiểm thử UI** | Google Chrome / Microsoft Edge (Desktop `1440×900` & Mobile Responsive `390×844`) | Kiểm thử DOM/Route tự động qua Flask `test_client()` |

---

## 2. Tổng hợp Kết quả Thực thi Toàn Dự án (Executive Summary)

### 2.1. Tổng hợp theo Cấp độ Kiểm thử (Đối soát khớp `TEST_CASES.md` & Checklist Mục 8–9)

| Cấp độ / Hạng mục kiểm thử | Tổng số ca (Total) | Đạt (Pass) | Thất bại (Fail) | Bỏ qua (Skipped) | Tỷ lệ Pass | Tham chiếu đặc tả |
| --- | :---: | :---: | :---: | :---: | :---: | --- |
| **Functional Test Cases (Pytest tự động)** | **58** | **58** | 0 | 0 | **100%** | `FUNC-01..FUNC-58` ([TEST_CASES.md](TEST_CASES.md)) |
| **UI Test Cases — Tự động (`pytest`)** | **4** | **4** | 0 | 0 | **100%** | `UI-AUTO-01..UI-AUTO-04` ([TEST_CASES.md](TEST_CASES.md)) |
| **UI Test Cases — Trình duyệt (`Manual UI`)** | **20** | **20** | 0 | 0 | **100%** | `UI-01..UI-20` ([TEST_CASES.md](TEST_CASES.md)) |
| **Integration Test Cases (Pytest tự động)** | **38** | **38** | 0 | 0 | **100%** | `INT-01..INT-38` ([TEST_CASES.md](TEST_CASES.md)) |
| **Tổng cộng Ca kiểm thử (`100 Pytest + 20 UI`)** | **120** | **120** | **0** | **0** | **100%** | **Đạt 120 / 120 ca** |
| **Kịch bản End-to-End (`Test Scenarios`)** | **5** | **5** | 0 | 0 | **100%** | `E2E-01..E2E-05` ([TEST_SCENARIOS_AND_DATA.md](TEST_SCENARIOS_AND_DATA.md)) |
| **Kiểm tra tĩnh Cú pháp (`py_compile` + `node --check`)** | **19** | **19** | 0 | 0 | **100%** | `12` module Python + `7` tệp JavaScript |

### 2.2. Thống kê Chi tiết theo Từng File `tests/test_*.py` (`100 / 100 PASSED` trong `52.47s`)

Lệnh thực thi trực tiếp:
```powershell
$env:ALLOW_TEST_DB_RESET = 'yes'
pytest -v --tb=short --durations=10
```

| File kiểm thử (`tests/`) | Số hàm `def test_*` | Total (Ca mở rộng) | Pass | Fail | Skipped | Phân bổ theo loại ca (`TEST_CASES.md`) | Kết quả |
| --- | :---: | :---: | :---: | :---: | :---: | --- | :---: |
| `tests/test_deva.py` | 23 | **45** | **45** | 0 | 0 | `33` Functional (`FUNC-01..33`) + `12` Integration (`INT-01..12`) | **100% PASS** |
| `tests/test_material_storage.py` | 16 | **34** | **34** | 0 | 0 | `16` Functional (`FUNC-34..49`) + `2` UI Auto (`UI-AUTO-03..04`) + `16` Integration (`INT-13..28`) | **100% PASS** |
| `tests/test_admin_and_exam.py` | 7 | **7** | **7** | 0 | 0 | `5` Functional (`FUNC-50..54`) + `1` UI Auto (`UI-AUTO-01`) + `1` Integration (`INT-29`) | **100% PASS** |
| `tests/test_sprint_acceptance_criteria.py` | 10 | **10** | **10** | 0 | 0 | `4` Functional (`FUNC-55..58`) + `1` UI Auto (`UI-AUTO-02`) + `5` Integration (`INT-30..34`) | **100% PASS** |
| `tests/test_sprint3_features.py` | 4 | **4** | **4** | 0 | 0 | `4` Integration liên phân hệ Sprint 3 (`INT-35..38`) | **100% PASS** |
| **TỔNG CỘNG (`pytest`)** | **60** | **100** | **100** | **0** | **0** | **`58` Functional + `4` UI Auto + `38` Integration** | **100% PASS (`52.47s`)** |

---

## 3. Lịch sử 3 Đợt Thực thi Kiểm thử theo Sprint (3 Sprint Execution Cycles)

| Đợt thực thi | Mốc Sprint & Commit | Phạm vi thực thi trọng tâm | Kết quả Pytest | Lỗi phát hiện & Xử lý | Kết luận đợt |
| --- | --- | --- | :---: | --- | :---: |
| **Đợt 1 — Nghiệm thu Sprint 1** | `17/11/2026` (`0d9b1c0` → `3d04e11`) | Lược đồ 13 bảng, Auth/RBAC, danh mục `Subject → Lesson`, Kho học liệu `unaccent`, Supabase PDF Signed URL (`test_deva.py`, `test_material_storage.py`) | **79 / 79 Pass** | Phát hiện & vá ngay `HOTFIX-01` (`NameError` trong `_material_data` tại `3d04e11`) | **Đạt Sprint 1** |
| **Đợt 2 — Nghiệm thu Sprint 2 & Rà soát QA** | `24/11 – 01/12/2026` (`34225dd` → `6cc3e2a`) | Cổng `/admin`, thi bấm giờ `/quiz`, autosave & offline resync, tự nộp quá hạn, `/quiz/results`, `/history` (`test_admin_and_exam.py`, `test_sprint_acceptance_criteria.py`) | **96 / 96 Pass** | Củng cố `HARDEN-01` (`34225dd`), khắc phục dứt điểm 6 lỗi QA `DEF-01..04, 06, 07` (`6cc3e2a`), phân loại `DEF-05` (`D-02`) | **Đạt Sprint 2** |
| **Đợt 3 — Nghiệm thu Sprint 3 & Tổng kết Release** | `06/12 – 14/12/2026` (`2d552da` → `458f98f`) | Luyện tập thích ứng `1.0–10.0` (`/practice`), phân loại đề & học liệu bổ trợ, gợi ý `LearningRule`, thống kê `/admin/analytics` (`test_sprint3_features.py` + hồi quy toàn bộ) | **100 / 100 Pass** | **0** lỗi mới mức Critical/High/Medium; toàn bộ 96 ca Sprint 1–2 giữ nguyên trạng thái Pass | **Đạt Toàn Hệ thống** |

---

## 4. Biên bản Thực thi 20 Ca Giao diện (`UI-01..UI-20`) & 5 Kịch bản `E2E-01..E2E-05`

### 4.1. Kết quả Thực thi 20 Ca UI Trình duyệt (`20 / 20 PASS`)

| Nhóm màn hình | Mã ca UI | Số ca | Kết quả thực tế ghi nhận | Minh chứng hình ảnh (`tests/report/evidence/`) | Trạng thái |
| --- | --- | :---: | --- | --- | :---: |
| Đăng nhập & Đăng ký (`/login`, `/register`) | `UI-01`, `UI-02` | 2 | Validate email/mật khẩu trực quan, khóa nút chống bấm đúp, điều hướng `student → /account` và `admin/teacher → /admin` chính xác. | `ui-login.png` | **2/2 Pass** |
| Không gian học tập & Kho tài liệu (`/account`, `/history`) | `UI-03` .. `UI-06` | 4 | Chuyển tab mượt, giữ query filter trên URL, tìm kiếm không dấu, hiển thị Empty State rõ ràng và render badge `topic` + tài liệu bổ trợ của đề thi. | `ui-account.png`, `ui-history.png` | **4/4 Pass** |
| Trình đọc PDF bảo mật (`/reading`) | `UI-07` (+ `UI-AUTO-03..04`) | 1 | Khung đọc PDF nhúng qua endpoint xác thực `/api/materials/<id>/file`, tiêu đề và nút quay lại hoạt động đúng, chặn tài liệu bị ẩn (`404`). | Log `test_material_storage.py` | **1/1 Pass** |
| Làm bài thi bấm giờ (`/quiz`) | `UI-08` .. `UI-11` | 4 | Question Palette cập nhật màu Đã làm / Đánh dấu cờ tức thời, nhãn `✓ Đã lưu tự động`, đồng hồ cảnh báo sắp hết giờ, modal xác nhận nộp bài đếm đúng câu trống. | `ui-quiz.png` | **4/4 Pass** |
| Luyện tập thích ứng (`/practice` — Sprint 3) | `UI-12` .. `UI-14` | 3 | Hiển thị badge năng lực `X.X/10` + hạng tiếng Việt, phản hồi đúng/sai + giải thích + độ lệch trình độ `+Δ`/`-Δ` sau từng câu, xử lý cạn kho câu & kết thúc sớm mượt. | `ui-practice.png` | **3/3 Pass** |
| Kết quả & Gợi ý ôn tập (`/quiz/results` — Sprint 2–3) | `UI-15`, `UI-16` | 2 | Hiển thị điểm `%`, Đạt/Chưa đạt, thời gian làm, công thức MathJax, phân tích tỷ lệ theo chủ đề và thẻ gợi ý `LearningRule` kèm lý do (cùng 2 trạng thái biên `100%` & thiếu học liệu). | `ui-results.png` | **2/2 Pass** |
| Cổng Quản trị & Thống kê (`/admin`, `/admin/analytics`) | `UI-17` .. `UI-20` | 4 | Sidebar SB Admin 2 responsive, xem trước LaTeX trực tiếp trong modal câu hỏi, CRUD `LearningRule` lọc tài liệu theo môn, biểu đồ Chart.js & bảng tỷ lệ sai cao nhất cập nhật đúng bộ lọc. | `ui-admin.png`, `ui-admin-analytics.png` | **4/4 Pass** |

### 4.2. Kết quả Thực thi 5 Kịch bản Liên phân hệ End-to-End (`5 / 5 PASS`)

| Mã kịch bản | Tên kịch bản nghiệp vụ xuyên suốt | Hàm kiểm thử tự động đối ứng | Kết quả |
| --- | --- | --- | :---: |
| **`E2E-01`** | Giảng viên biên soạn Môn/Bài/Tài liệu PDF/Đề thi → Học viên tra cứu, đọc PDF → Giảng viên ẩn nội dung thu hồi quyền tức thời | `test_ac_1_9_end_to_end_admin_update_reflected_to_learner`, `test_assessment_classification_...` | **PASS** |
| **`E2E-02`** | Học viên thi bấm giờ → Autosave & khôi phục sau F5 / mất mạng → Tự nộp hết giờ → Xem kết quả & chặn học viên khác (`404`) | `test_exam_autosave_resume_submit_and_history`, `test_ac_2_3_...`, `test_ac_2_4_...`, `test_ac_2_5_...`, `test_ac_2_7_...` | **PASS** |
| **`E2E-03`** | Học viên luyện tập thích ứng trên `/practice` → Điều chỉnh độ khó tăng/giảm, không lặp câu → Tự chốt khi cạn kho câu (`pool_exhausted`), độc lập với `/quiz` | `test_adaptive_practice_level_adjustment_no_repeat_and_exhaustion` | **PASS** |
| **`E2E-04`** | Giảng viên tạo `LearningRule` → Học viên nộp bài nhận gợi ý cá nhân hóa kèm lý do (kiểm chứng đủ 3 nhánh: yếu / `100%` / môn chưa có học liệu) & bảo mật `404` | `test_result_analysis_learning_rules_reasons_edge_cases_and_privacy` | **PASS** |
| **`E2E-05`** | Kiểm soát RBAC (`401`/`403`) và đối khớp số liệu thống kê KPI, 5 khoảng điểm, độ phủ ngân hàng câu hỏi & top câu/chủ đề sai cao nhất trên `/admin/analytics` | `test_admin_analytics_metrics_distribution_hardest_items_and_rbac` | **PASS** |

---

## 5. Thống kê Hiệu năng Thực thi (`Top 10 Slowest Pytest Durations`)

Trích xuất trực tiếp từ phiên chạy `pytest -v --tb=short --durations=10` ngày `14/12/2026` (tổng thời gian `52.47s` cho `100` ca, trung bình `0.52s/ca` bao gồm cả `TRUNCATE 13 bảng` trên PostgreSQL 16):

| Hạng | Thời gian | Giai đoạn | Ca kiểm thử |
| :---: | :---: | :---: | --- |
| 1 | `1.13s` | `call` | `tests/test_sprint3_features.py::test_result_analysis_learning_rules_reasons_edge_cases_and_privacy` |
| 2 | `0.99s` | `setup` | `tests/test_admin_and_exam.py::test_admin_pages_and_overview_access` *(khởi tạo Alembic migration đầu phiên)* |
| 3 | `0.89s` | `call` | `tests/test_sprint3_features.py::test_assessment_classification_materials_related_topics_and_visibility` |
| 4 | `0.74s` | `call` | `tests/test_sprint3_features.py::test_adaptive_practice_level_adjustment_no_repeat_and_exhaustion` |
| 5 | `0.65s` | `call` | `tests/test_sprint_acceptance_criteria.py::test_ac_1_6_auth_register_login_role_redirect_and_password_hash` *(băm Werkzeug scrypt)* |

---

## 6. Đánh giá Tiêu chí Kết thúc & Kết luận Nghiệm thu (Exit Criteria & Sign-off)

Đối chiếu với Tiêu chí Kết thúc (Exit Criteria) đã đề ra tại Mục 6.1 của [TEST_PLAN.md](TEST_PLAN.md):

1. **Tỷ lệ đạt kiểm thử tự động**: Đạt **100 / 100 (`100%`)** ca `pytest` trên PostgreSQL 16 thật (`exam_test`), `0` ca thất bại, `0` ca bỏ qua.
2. **Tỷ lệ đạt giao diện & luồng tích hợp**: Đạt **20 / 20 (`100%`)** ca kiểm thử UI trình duyệt và **5 / 5 (`100%`)** kịch bản End-to-End xuyên suốt Sprint 1–3.
3. **Chất lượng & Khắc phục lỗi**: Toàn bộ **8/8 lỗi kỹ thuật** phát hiện trong quá trình phát triển và QA (`DEF-01..04, DEF-06, DEF-07`, `3d04e11`, `34225dd`) đã được sửa và xác minh đóng ([BUG_REPORT.md](BUG_REPORT.md)); **0 lỗi Critical / High / Medium còn tồn đọng**.
4. **An toàn bảo mật**: Đảm bảo không rò rỉ đáp án đúng (`is_correct`) trước khi nộp bài, không rò rỉ khóa bí mật `SUPABASE_SECRET_KEY`, cách ly hoàn toàn kết quả cá nhân giữa các học viên (`404`) và tuân thủ chặt chẽ ma trận phân quyền RBAC 4 tác nhân.

**Kết luận**: Hệ thống **Adaptive Exam and Learn (VISE)** **ĐẠT YÊU CẦU NGHIỆM THU KỸ THUẬT** cho toàn bộ phạm vi cam kết của Sprint 1, Sprint 2 và Sprint 3 (25/25 PBI — 119/119 Story Points), sẵn sàng cho buổi báo cáo và bảo vệ đồ án Tuần 16.
