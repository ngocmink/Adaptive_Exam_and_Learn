# Báo lỗi câu hỏi (Question reports)

Học viên báo lỗi các câu hỏi trắc nghiệm có vấn đề (sai đáp án, đề không rõ, lỗi hiển thị…); giáo viên/admin xem hàng đợi, sửa câu trong Ngân hàng câu hỏi và phản hồi cho học viên. Mục tiêu: nâng chất lượng ngân hàng câu hỏi (F-03) bằng phản hồi trực tiếp từ người làm bài.

## Phạm vi chức năng

| STT | Chức năng | Mô tả |
|---|---|---|
| 1 | Gửi báo lỗi | Nút **⚑ Báo lỗi** trên từng câu ở trang kết quả, trong Sổ tay lỗi sai và sau khi trả lời trong luyện tập thích ứng; chọn loại lỗi + mô tả. |
| 2 | Xem báo lỗi của tôi | Trang `/reports`: trạng thái (Chờ xử lý / Đã sửa / Từ chối) và phản hồi của giáo viên. |
| 3 | Hàng đợi báo lỗi (GV/Admin) | Trang `/admin/question-reports` (link “Báo lỗi câu hỏi” ở thanh bên Admin); lọc trạng thái, môn, loại lỗi; câu bị báo nhiều xếp trước. |
| 4 | Xử lý báo lỗi | Đánh dấu **Đã sửa** / **Từ chối** kèm phản hồi; có thể áp dụng cho mọi báo lỗi đang chờ của cùng câu; mở lại khi cần. |
| 5 | Chống gửi trùng | Mỗi học viên tối đa 1 báo lỗi đang chờ cho mỗi câu; chỉ báo lỗi câu mình đã làm. |

## Quy tắc nghiệp vụ

| Mã | Quy tắc |
|---|---|
| R1 | Loại lỗi: `wrong_answer` (Sai đáp án), `unclear` (Đề không rõ ràng), `display_error` (Lỗi hiển thị), `other` (Khác — bắt buộc mô tả). |
| R2 | Mô tả và phản hồi tối đa 1000 ký tự. |
| R3 | Từ chối bắt buộc ghi lý do. |
| R4 | Sau khi báo lỗi được xử lý, học viên có thể báo lỗi lại câu đó nếu vẫn thấy sai. |
| R5 | Partial unique index `uq_question_reports_one_pending (user_id, question_id) WHERE status='pending'` đảm bảo không trùng kể cả khi gửi đồng thời. |
| R6 | Chỉ báo lỗi được câu đã có trong lượt làm của chính học viên: lượt thi đã nộp, hoặc câu luyện tập đã được chấm. |

## User story

**As a student**, I want to report a question I think is wrong so that teachers can fix it and I get an answer.
**As a teacher/admin**, I want a prioritized queue of learner reports so that I can fix faulty questions quickly.

1. **AC1** — `POST /api/questions/<id>/reports` creates a `pending` report only for a question the caller answered (completed attempt or graded practice answer); otherwise 404. Invalid category, missing description for `other`, or text > 1000 chars → 400. A second pending report for the same question → 409.
2. **AC2** — `GET /api/my/question-reports` returns only the caller's reports (filter `status`, paginated) including staff response and handling time.
3. **AC3** — `GET /api/admin/question-reports` (teacher/admin only) lists reports filtered by `status` (default `pending`), `subject_id`, `category`, ordered by number of pending reports on the same question, then oldest first; each item includes reporter, options with the current correct answer, explanation and `pending_reports_for_question`. `GET /api/admin/question-reports/summary` returns counts by status, subjects and categories.
4. **AC4** — `PATCH /api/admin/question-reports/<id>` sets `resolved` / `rejected` / `pending` with `staff_response`, records `handled_by` / `handled_at`; `rejected` requires a reason; `apply_to_all_pending: true` applies the same decision to every pending report of that question; re-opening is refused (409) if the learner already has another pending report for it.
5. **AC5** — Anonymous callers get 401 on APIs; students get 403 on staff APIs and are redirected from the staff page; state-changing requests require CSRF.

Tests: `tests/test_question_reports.py`.

## Kỹ thuật

- Model `app/models/question_report.py`, migration `20261221_10_question_reports.py` (revises `20261221_03`, head hiện tại của `v2`).
- Blueprint `app/reports/routes.py`.
- UI: `js/question_report.js` (hộp thoại dùng chung), `templates/reports.html` + `js/reports.js`, `templates/admin_question_reports.html` + `js/admin_question_reports.js`.
- Tích hợp **Sổ tay lỗi sai** (`v2`): nút ⚑ Báo lỗi trên từng thẻ câu trong `/mistakes` (`js/mistakes.js`, `templates/mistakes.html`).
- Thay đổi nhỏ ở `templates/results.html` (nút báo lỗi, meta CSRF), `templates/practice.html` + `js/practice.js` (nút báo lỗi sau phản hồi), `templates/account.html` và `templates/admin_dashboard.html` (link).
