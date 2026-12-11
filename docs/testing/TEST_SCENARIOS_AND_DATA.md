# Kịch bản Kiểm thử End-to-End (Test Scenarios) & Dữ liệu Kiểm thử (Test Data)

Tài liệu này đặc tả **5 kịch bản kiểm thử liên phân hệ (`E2E-01..E2E-05`)** và **3 bộ dữ liệu kiểm thử cô lập (`TD-01..TD-03`)** của hệ thống **Adaptive Exam and Learn (VISE)**.

---

## Phần A — 5 Kịch bản Kiểm thử End-to-End (Test Scenarios — 5/5 Pass)

### `E2E-01`: Chu trình Quản trị biên soạn Học liệu & Đề thi đến Học viên tra cứu (Sprint 1)
- **Tác nhân**: `Teacher` / `Admin` → `Student`
- **Luồng thực hiện**:
  1. Giảng viên đăng nhập `/admin`, tạo Môn học mới, thêm Bài học (`status="published"`), tải lên Tài liệu PDF gắn vào bài học và tạo bộ Câu hỏi trắc nghiệm 4 đáp án.
  2. Giảng viên tạo Đề thi, gắn chủ đề (`topic`), liên kết bài học và tài liệu bổ trợ.
  3. Học viên đăng nhập `/account`, tìm kiếm không dấu, lọc theo môn học & bài học, mở đọc tài liệu PDF trên `/reading` và xem thông tin đề thi cùng tài liệu bổ trợ.
  4. Giảng viên tạm ẩn (`toggle-status`) tài liệu hoặc môn học → Học viên tải lại trang và xác nhận nội dung bị ẩn hoàn toàn trên cả danh sách lẫn endpoint tải file (`404`).
- **Minh chứng tự động**: `tests/test_sprint_acceptance_criteria.py::test_ac_1_9_end_to_end_admin_update_reflected_to_learner`, `tests/test_sprint3_features.py::test_assessment_classification_materials_related_topics_and_visibility`.
- **Kết quả**: **Pass**.

### `E2E-02`: Luồng Thi cố định có bấm giờ, Tự lưu khi mất mạng, Tự thu bài hết giờ & Xem lại kết quả (Sprint 2)
- **Tác nhân**: `Student 1`, `Student 2`
- **Luồng thực hiện**:
  1. `Student 1` mở đề thi `/quiz?id=<id>`, hệ thống khởi tạo `Attempt(status="in_progress")` và đếm ngược thời gian.
  2. Học viên chọn đáp án từng câu (autosave), tải lại trang (F5) để kiểm chứng đáp án đã chọn và thời gian còn lại không bị reset; mô phỏng mất mạng tạm thời rồi gửi batch resync `POST /api/attempts/<id>/answers`.
  3. Nộp bài (hoặc hết giờ tự động chấm điểm server-side): mọi thao tác ghi đè đáp án sau đó đều bị từ chối (`409`); trang `/quiz/results` hiển thị điểm, trạng thái Đạt/Chưa đạt, lời giải thích từng câu và cập nhật bảng lịch sử `/account`.
  4. `Student 2` cố tình truy cập `/quiz/results?attempt_id=<id_của_Student_1>` → bị chặn với mã `404`.
- **Minh chứng tự động**: `tests/test_admin_and_exam.py::test_exam_autosave_resume_submit_and_history`, `tests/test_sprint_acceptance_criteria.py::test_ac_2_3_...`, `test_ac_2_4_...`, `test_ac_2_5_...`, `test_ac_2_7_...`.
- **Kết quả**: **Pass**.

### `E2E-03`: Luồng Luyện tập Thích ứng theo trình độ & Xử lý cạn kho câu hỏi (Sprint 3 — WBS 3.2)
- **Tác nhân**: `Student`
- **Luồng thực hiện**:
  1. Học viên mở `/practice`, chọn Môn học và Chủ đề; hệ thống ước lượng trình độ khởi điểm (`5.0/10` hoặc dựa trên 30 câu gần nhất).
  2. Bắt đầu phiên luyện tập: hệ thống chọn câu hỏi có độ khó gần trình độ hiện tại nhất trong phạm vi chủ đề đã chọn.
  3. Trả lời **Đúng** → trình độ tăng lên, câu tiếp theo được chọn ở mức khó cao hơn; trả lời **Sai** → trình độ giảm xuống, câu tiếp theo điều chỉnh dễ hơn; đảm bảo **không lặp lại bất kỳ câu nào** trong cùng phiên.
  4. Khi kho câu hỏi phù hợp trong chủ đề đã hết trước số câu mục tiêu (hoặc học viên bấm Kết thúc sớm), phiên tự động chốt điểm an toàn (`completion_reason="pool_exhausted"`), đồng thời container nội bộ `__ADAPTIVE_ENGINE__` không xuất hiện trong danh sách đề thi cố định.
- **Minh chứng tự động**: `tests/test_sprint3_features.py::test_adaptive_practice_level_adjustment_no_repeat_and_exhaustion`.
- **Kết quả**: **Pass**.

### `E2E-04`: Phân tích Kết quả theo `LearningRule` & Cá nhân hóa Gợi ý Ôn tập (Sprint 3 — WBS 3.4)
- **Tác nhân**: `Teacher` → `Student 1`, `Student 2`
- **Luồng thực hiện**:
  1. Giảng viên cấu hình `LearningRule` cho môn học (ví dụ `topic:Hoa huu co < 60` gắn với tài liệu ôn tập đích).
  2. **Nhánh A (Cần ôn tập)**: `Student 1` nộp bài đạt tỷ lệ thấp ở chủ đề đó → nhận danh sách chủ đề yếu, lời khuyên từ `LearningRule`, tài liệu PDF gợi ý và bài luyện tập/nút luyện tập thích ứng kèm lý do cụ thể (`recommendations_ready`).
  3. **Nhánh B (Đạt tuyệt đối 100%)**: `Student 1` làm lại đạt `100%` → hệ thống trả trạng thái `no_review_needed` kèm thông báo chúc mừng, không ép ôn tập thừa.
  4. **Nhánh C (Môn chưa có học liệu bổ trợ)**: Làm sai ở môn chưa có tài liệu/đề luyện tập active → hệ thống trả thông báo rõ ràng `no_matching_content`.
  5. `Student 2` gọi API gợi ý trên `attempt_id` của `Student 1` → bị từ chối `404`.
- **Minh chứng tự động**: `tests/test_sprint3_features.py::test_result_analysis_learning_rules_reasons_edge_cases_and_privacy`.
- **Kết quả**: **Pass**.

### `E2E-05`: Giám sát Thống kê Học tập & Ngân hàng Câu hỏi dành cho Quản trị viên (Sprint 3 — WBS 3.5)
- **Tác nhân**: `Anonymous`, `Student`, `Admin` / `Teacher`
- **Luồng thực hiện**:
  1. Người dùng chưa đăng nhập và `Student` truy cập `/admin/analytics` hoặc `/api/admin/analytics` đều bị chặn (`401` / `403` / `302`).
  2. Sau khi có các lượt thi hoàn thành và đang làm dở, `Admin` mở `/admin/analytics`, lọc theo môn học và đề thi.
  3. Hệ thống tính toán khớp tuyệt đối: số lượt bắt đầu, số lượt hoàn thành, tỷ lệ hoàn thành (`%`), điểm trung bình, phân bố điểm 5 khoảng (`0-20` đến `80-100`), số câu hỏi đã dùng/chưa dùng và bảng xếp hạng câu hỏi/chủ đề có tỷ lệ sai cao nhất kèm số lượt trả lời.
- **Minh chứng tự động**: `tests/test_sprint3_features.py::test_admin_analytics_metrics_distribution_hardest_items_and_rbac`.
- **Kết quả**: **Pass**.

---

## Phần B — 3 Bộ Dữ liệu Kiểm thử (Test Data — 3/3 Hoàn thành)

Toàn bộ dữ liệu kiểm thử đều **cô lập hoàn toàn**, **không chứa thông tin cá nhân thật (PII)** và không lưu mật khẩu dạng văn bản thuần trong mã nguồn:

1. **`TD-01` — Bộ dữ liệu Seed chuẩn qua Flask CLI (`app/seed/import_excel.py` :: `seed_demo`)**:
   - Tạo bộ dữ liệu nền idempotent gồm 3 tài khoản vai trò mẫu (`admin@example.com`, `teacher@example.com`, `student@example.com` với mật khẩu truyền qua biến môi trường và băm bằng Werkzeug), cùng môn học, bài học, tài liệu PDF, ngân hàng câu hỏi 4 lựa chọn và đề thi mẫu.
2. **`TD-02` — Bộ 7 tệp dữ liệu học liệu & câu hỏi thực tế (`seed_data/` & `app/seed/import_database_excel.py`)**:
   - Gồm `seed_data/database_data.xlsx`, `seed_data/quiz.xlsx`, `seed_data/tailieu.xlsx`, `seed_data/users.xlsx`, `seed_data/ScoreDatabase.xlsx`, `seed_data/chatbot.xlsx`, `seed_data/Data.csv`.
   - Kiểm thử quy trình import hàng loạt, chuẩn hóa độ khó `1.0–10.0`, kiểm tra rollback nguyên tử khi dữ liệu bẩn và tự đồng bộ sequence khóa chính PostgreSQL.
3. **`TD-03` — Bộ dữ liệu Fixture động cô lập theo từng ca `pytest` (`tests/conftest.py` & `tests/test_*.py`)**:
   - Mỗi test tự sinh dữ liệu biên chuyên biệt (đề thi hết hạn thời gian, câu hỏi độ khó phân tầng `3.0 / 5.0 / 7.0 / 8.0` để ép cạn kho câu thích ứng, môn học rỗng học liệu để test `no_matching_content`, payload path traversal `../` để test bảo mật Storage) và tự động `TRUNCATE ... RESTART IDENTITY CASCADE` giữa các ca trên DB `exam_test` (có chốt chặn `ALLOW_TEST_DB_RESET=yes`).
