# Đặc tả Ca kiểm thử Chức năng & Phân quyền (Functional Test Cases)

> **Ánh xạ Checklist:** Dòng **17 — Functional test case** (Mục 8: Test)  
> **Commit kiểm chứng:** `2d552da` (Sprint 1–3) · **Kết quả tự động:** **59/59 ca Pytest chức năng PASS (100%)** · **Đặc tả nghiệp vụ:** **45 ca chức năng** (`TC-01..TC-50`: **44 PASS**, 1 Partial `TC-30`)

---

## 1. Tổng hợp Kiểm thử Chức năng Tự động (59 ca Pytest / 29 hàm)

| STT | File kiểm thử | Hàm kiểm thử (`def test_*`) | Số ca mở rộng | Nhóm chức năng / Nghiệp vụ xác minh | Trạng thái (`6cc3e2a`) |
|---|---|---|---|---|---|
| 1 | `test_deva.py` | `test_role_permissions` | 9 | Ma trận RBAC `admin` (200), `teacher` (200), `student` (403) trên 3 endpoint `/api/admin/{questions,materials,assessments}` | PASS |
| 2 | `test_deva.py` | `test_anonymous_and_forged_role` | 1 | Chặn anonymous (401), chặn giả mạo `session['role']='admin'` (403), chặn `user_id=999999` không tồn tại (401) | PASS |
| 3 | `test_deva.py` | `test_question_detail_and_flask_login_session` | 1 | Đọc chi tiết câu hỏi qua phiên Flask-Login (`_user_id`), đúng 4 đáp án & 1 đáp án đúng, ID không tồn tại → 404 | PASS |
| 4 | `test_deva.py` | `test_filters_pagination_and_stable_order` | 1 | Lọc câu hỏi theo `subject_id`, `difficulty`, `topic`; phân trang ổn định (`total_records`, `total_pages`, trang vượt biên) | PASS |
| 5 | `test_deva.py` | `test_bad_filters` | 7 | Từ chối tham số truy vấn không hợp lệ (`page=0`, `page=no`, `limit=101`, `limit=-1`, `subject_id=x`, `difficulty=unknown`, `include_inactive=maybe`) → 400 | PASS |
| 6 | `test_deva.py` | `test_inactive_and_subject_counts` | 2 | Ẩn `Material`/`Assessment` khi `is_active=False`, cờ `include_inactive=true`, đồng bộ `material_count`/`assessment_count` ở `/api/subjects` | PASS |
| 7 | `test_deva.py` | `test_subject_visibility_and_assessment_metadata` | 1 | Lọc đề thi theo `type=practice`, kiểm tra `question_count`, ẩn mảng `questions` khỏi summary, từ chối `type=wrong` (400), ẩn môn học inactive | PASS |
| 8 | `test_deva.py` | `test_accent_insensitive_search_and_literal_wildcard` | 1 | Tìm kiếm tiếng Việt không dấu (`giai tich` khớp `Giải tích 100%`) và thoát ký tự wildcard `%` an toàn | PASS |
| 9 | `test_deva.py` | `test_numeric_difficulty_rejects_invalid_filter` | 6 | Từ chối độ khó ngoài miền/không hợp lệ (`0`, `11`, `NaN`, `Infinity`, `easy`, `true`) → 400 | PASS |
| 10 | `test_deva.py` | `test_numeric_difficulty_fractional_filter_and_bounds` | 1 | Hỗ trợ độ khó thập phân (`2.5`), kiểm tra biên `[1, 10]` ở tầng ORM (`10.1` → `ValueError`) và tầng DB (`0` → `IntegrityError`) | PASS |
| 11 | `test_material_storage.py` | `test_anonymous_cannot_sign` | 1 | Anonymous gọi `/api/materials/<id>/file` → 401, header `Cache-Control: private, no-store`, không gọi signer | PASS |
| 12 | `test_material_storage.py` | `test_active_content_available_to_authenticated_roles` | 3 | Cả 3 vai trò (`admin`, `teacher`, `student`) đọc tài liệu active nhận 302 + `Cache-Control: private, no-store` + `Referrer-Policy: no-referrer` | PASS |
| 13 | `test_material_storage.py` | `test_unavailable_content_never_signed` | 3 | Tài liệu bị ẩn, môn học cha bị ẩn, hoặc ID không tồn tại → 404 và tuyệt đối không gọi signer | PASS |
| 14 | `test_material_storage.py` | `test_legacy_pdf_url_still_works` | 1 | Tương thích ngược tài liệu cũ `file_url='pdf/GTC1.pdf'` → 302 `/static/pdf/GTC1.pdf` | PASS |
| 15 | `test_material_storage.py` | `test_admin_can_attach_and_replace_storage_source` | 1 | Giảng viên gắn `storage_path`, đổi tiêu đề giữ nguyên đường dẫn, thay bằng `file_url` tự xóa `storage_path` cũ | PASS |
| 16 | `test_material_storage.py` | `test_student_cannot_attach_storage_source` | 1 | Học viên gọi `POST /api/admin/materials` → 403 Forbidden | PASS |
| 17 | `test_material_storage.py` | `test_admin_rejects_invalid_source` | 7 | Từ chối 7 payload nguồn PDF không hợp lệ (`../`, URL trong `storage_path`, sai bucket, truyền cả 2 nguồn, `.txt`, thiếu path, rỗng) → 400 | PASS |
| 18 | `test_admin_and_exam.py` | `test_admin_subject_and_lesson_crud` | 1 | CRUD Môn học (chặn trùng `code` 409, toggle trạng thái) + CRUD Bài học (xóa cứng khi chưa có liên kết) | PASS |
| 19 | `test_admin_and_exam.py` | `test_admin_material_lesson_link_and_toggle` | 1 | Gán `lesson_ids` cho tài liệu, kiểm tra `lesson_codes`, toggle active, xóa bài học đang có liên kết tự chuyển sang `archived` | PASS |
| 20 | `test_admin_and_exam.py` | `test_admin_assessment_detail_and_user_role_management` | 1 | Cập nhật `question_items` có trọng số (`points: 2.5`), chỉ `admin` đổi vai trò user (`teacher` → 403), chặn admin tự hạ quyền (400) | PASS |
| 21 | `test_admin_and_exam.py` | `test_exam_autosave_resume_submit_and_history` | 1 | Tạo attempt `in_progress`, auto-save từng câu, reload giữ nguyên attempt, nộp bài chấm chính xác (`33.3%`), nộp lặp idempotent, kiểm tra `/api/attempts` & summary | PASS |
| 22 | `test_admin_and_exam.py` | `test_expired_attempt_auto_submits` | 1 | Phiên thi quá hạn khi gửi auto-save tự động nộp (`expired: true`, `status='completed'`), giữ đúng điểm các câu đã lưu trước hạn | PASS |
| 23 | `test_sprint_acceptance_criteria.py` | `test_ac_1_6_auth_register_login_role_redirect_and_password_hash` | 1 | Đăng ký hỗ trợ 4 `study_type` (kể cả `auditory`), hash mật khẩu, từ chối sai mật khẩu (401), điều hướng đúng vai trò (`/account` vs `/admin`) | PASS |
| 24 | `test_sprint_acceptance_criteria.py` | `test_ac_1_7_library_search_subject_lesson_filter_metadata_and_pagination` | 1 | Tìm kiếm từ khóa + lọc `lesson_id` + kiểm tra metadata đề thi (`author_name`, `duration_minutes`, `question_count`, `subject_name`) & phân trang | PASS |
| 25 | `test_sprint_acceptance_criteria.py` | `test_ac_1_8_admin_teacher_crud_and_rbac` | 1 | Chặn anonymous (401) & student (403) trên Admin Write API; teacher tạo/sửa/ẩn mềm tài liệu nhất quán với DB | PASS |
| 26 | `test_sprint_acceptance_criteria.py` | `test_ac_2_3_exam_ownership_reload_persistence_and_locked_after_submit_or_timeout` | 1 | Sở hữu phiên thi (người khác lưu/nộp → 404), reload giữ đáp án, khóa sửa sau nộp (409), quá hạn 1 giây từ chối lưu đáp án mới và tự nộp | PASS |
| 27 | `test_sprint_acceptance_criteria.py` | `test_ac_2_4_submit_autosubmit_closed_page_server_grading_and_idempotency` | 1 | Bỏ qua đáp án gửi trễ sau hạn, nộp lặp không tạo trùng Attempt, đóng tab quá hạn được tự động chốt khi admin xem `/api/admin/overview` | PASS |
| 28 | `test_sprint3_features.py` | `test_adaptive_practice_level_adjustment_no_repeat_and_exhaustion` | 1 | Luyện tập thích ứng (WBS 3.1–3.2): trình độ khởi đầu `5.0`, tăng/giảm độ khó theo đáp án, không lặp câu, cạn kho (`pool_exhausted`), kết thúc sớm, giữ nguyên chế độ thi cố định & sở hữu phiên (`404`) | PASS |
| 29 | `test_sprint3_features.py` | `test_assessment_classification_materials_related_topics_and_visibility` | 1 | Phân loại đề thi & tài liệu bổ trợ (WBS 3.3): gắn `topic`, `lesson_ids`, `material_ids`, lọc theo `lesson_id`, `/api/assessments/<id>/resources` chặn anonymous (`401`) & ẩn tức thời mục tiêu inactive/archived | PASS |

**Tổng tự động chức năng:** **29 hàm `def test_*` → 59/59 ca PASS (100%)**.

---

## 2. Bộ Đặc tả Kiểm thử Chức năng theo Phân hệ (45 ca đối chiếu Nghiệm thu `TC-01..TC-50`)

### 2.1. Phân hệ F-01: Tài khoản & Phân quyền (`US-01..US-04`)

| Mã ca | Truy vết US / AC | Mô tả thao tác & dữ liệu đầu vào | Kết quả kỳ vọng | Ánh xạ kiểm chứng (`6cc3e2a`) | Kết quả |
|---|---|---|---|---|---|
| **TC-01** | `US-01.AC1, AC4` | Đăng ký tài khoản học viên hợp lệ (email, mật khẩu ≥ 6 ký tự, họ tên, `study_type=auditory`). | HTTP `201`, tạo 1 user `role=student`, mật khẩu lưu dạng hash (`scrypt`/`pbkdf2`), response không lộ `password_hash`. | `test_ac_1_6` + `QA-02` | **PASS** |
| **TC-02** | `US-01.AC2, AC3` | Đăng ký trùng email khác hoa/thường và khoảng trắng (`  ESC@EXAMPLE.TEST `), email sai định dạng, tên rỗng, mật khẩu < 6 ký tự. | Trùng email → `409`; dữ liệu sai → `400`; không tạo bản ghi trùng hoặc dở dang. | `QA-02` + `test_invalid_role_and_email_case` | **PASS** |
| **TC-03** | `US-01.AC4` | Gửi `role="admin"` hoặc `role="teacher"` trong payload `POST /api/auth/register`. | Tài khoản tạo ra luôn là `student`, không thể tự leo thang quyền. | `QA-02` | **PASS** |
| **TC-04** | `US-02.AC1, AC2, AC4` | Đăng nhập với 3 vai trò `student`, `teacher`, `admin`; tải lại và gọi `GET /api/auth/me`. | Phiên đăng nhập duy trì ổn định; `student` chuyển `/account`; `teacher`/`admin` chuyển `/admin`. | `test_ac_1_6` + `QA-01` | **PASS** |
| **TC-05** | `US-02.AC3, AC4; US-04.AC2` | Đăng nhập sai mật khẩu / email không tồn tại; giả mạo `session['role']='admin'`, `session['user_id']='abc'` hoặc `True`. | Sai thông tin → `401`; giả mạo role → `403`; `user_id` sai kiểu → `401` an toàn (đã vá tại `6cc3e2a`). | `test_anonymous_and_forged_role` + `QA-05` | **PASS** |
| **TC-06** | `US-03.AC1..AC3` | Đăng nhập → Đăng xuất → Gọi `/api/auth/me` → Đăng nhập lại với `WTF_CSRF_ENABLED=True`; thử POST thiếu `X-CSRF-Token`. | Thiếu CSRF → `400`; đăng xuất xóa phiên (`/api/auth/me` → `401`); đăng nhập lại thành công. | `QA-01` | **PASS** |
| **TC-07** | `US-04.AC1, AC2` | Anonymous và `student` gọi toàn bộ nhóm API đọc/ghi quản trị `/api/admin/*`. | Anonymous → `401`; `student` → `403`; không thay đổi dữ liệu DB. | `test_role_permissions` + `test_ac_1_8` | **PASS** |
| **TC-08** | `US-04.AC4` | `teacher`/`admin` thao tác CRUD tài liệu/câu hỏi/đề thi; `teacher` thử đổi role user; `student` truy cập trực tiếp URL. | `teacher`/`admin` thao tác nội dung thành công; chỉ `admin` đổi được role (`teacher` → `403`); `student` bị chặn ở server. | `test_admin_assessment_detail_and_user_role_management` + `test_ac_1_8` | **PASS** |

### 2.2. Phân hệ F-02: Kho tài liệu, Đề thi & Đọc PDF (`US-05..US-08`)

| Mã ca | Truy vết US / AC | Mô tả thao tác & dữ liệu đầu vào | Kết quả kỳ vọng | Ánh xạ kiểm chứng (`6cc3e2a`) | Kết quả |
|---|---|---|---|---|---|
| **TC-09** | `US-05.AC1` | Gọi `GET /api/subjects` khi có môn active/inactive và nhiều tài liệu/đề thi. | Chỉ trả môn `is_active=True`; `material_count` và `assessment_count` chính xác, không bị nhân bản do JOIN. | `test_inactive_and_subject_counts` + `test_subject_visibility_and_assessment_metadata` | **PASS** |
| **TC-10** | `US-05.AC2..AC4` | Gọi `GET /api/lessons?subject_id=S1`, thử `subject_id=x`, kiểm tra bài `draft` và `archived`. | Chỉ trả bài `published` theo đúng `order_num`; `subject_id=x` → `400` (đã vá tại `6cc3e2a`). | `QA-03` | **PASS** |
| **TC-11** | `US-05.AC2; US-12.AC3` | Chọn Môn và Bài học trên giao diện học viên, đối chiếu ID gửi lên `/api/lessons` và `/api/materials`. | Nhãn hiển thị, ID lọc và danh sách tài liệu khớp hoàn toàn, không nhầm `subject_id` với `lesson_id`. | `test_ac_1_7` + `ui-account.png` | **PASS** |
| **TC-12** | `US-06.AC1, AC2` | Kết hợp `search` (có dấu & không dấu), `subject_id`, `lesson_id`, `difficulty` trên `/api/materials`. | Chỉ trả tài liệu active khớp đủ điều kiện lọc cùng metadata (`lesson_code`, `difficulty`, `subject_name`). | `test_ac_1_7` + `test_accent_insensitive_search_and_literal_wildcard` | **PASS** |
| **TC-13** | `US-05.AC4; US-06.AC3, AC4` | Phân trang nhiều trang, truyền `page=0`, `limit=101`, `difficulty=0/11/NaN`, tìm ký tự `%`, `_` và từ khóa không có kết quả. | Tham số sai → `400`; ký tự `%`/`_` được thoát literal (đã vá tại `6cc3e2a`); không có kết quả trả mảng rỗng + tổng = 0. | `test_bad_filters` + `test_numeric_difficulty_rejects_invalid_filter` + `QA-04` | **PASS** |
| **TC-14** | `US-06.AC1, AC3; US-12.AC3` | Tài liệu `M1` gắn đồng thời vào `L1` và `L2`; gọi `GET /api/materials?lesson_id=L2`. | HTTP `200`, không lỗi trùng alias SQL, `M1` xuất hiện đúng 1 lần nhờ `IN (SELECT ...)` + `GROUP BY`. | `QA-04` + `test_ac_1_7` | **PASS** |
| **TC-15** | `US-07.AC1; US-25.AC3` | Học viên mở trang đọc `/reading?id=M1` và gọi `/api/materials/M1/file`. | Trang đọc nhúng đúng `/api/materials/<id>/file`, không lộ khóa Supabase hay token trong HTML. | `test_reader_uses_authorized_endpoint` | **PASS** |
| **TC-16** | `US-07.AC2` | Gọi `/api/materials/<id>/file` khi chưa đăng nhập, tài liệu inactive, môn cha inactive hoặc ID không tồn tại. | Anonymous → `401`; không khả dụng → `404`; không bao giờ gọi signer trước bước kiểm tra quyền. | `test_anonymous_cannot_sign` + `test_unavailable_content_never_signed` | **PASS** |
| **TC-17** | `US-07.AC3, AC5` | Kiểm tra header response và thời hạn Signed URL từ `create_pdf_url()`. | Header `Cache-Control: private, no-store`, `Referrer-Policy: no-referrer`; `expiresIn=3600` (1 giờ); URL cùng origin Supabase. | `test_active_content_available_to_authenticated_roles` + `test_signer_encodes_path_and_uses_bounded_expiry` | **PASS** |
| **TC-18** | `US-07.AC4` | Giả lập thiếu `SUPABASE_SECRET_KEY`, lỗi mạng `URLError`, lỗi HTTP `403`, URL phản hồi giả mạo. | Trả `503`/`502` có kiểm soát, không rò rỉ khóa hay thông điệp lỗi upstream về client. | `test_upstream_failure_does_not_leak_details` + `test_missing_storage_configuration` + `test_signer_rejects_invalid_upstream_urls` | **PASS** |
| **TC-19** | `US-07.AC5` | Mở tài liệu `pdf/GTC1.pdf` cũ và thử tấn công path traversal `/static/pdf/../../config.py`. | File cũ trả `302 /static/pdf/GTC1.pdf`; traversal bị chặn `404`. | `test_legacy_pdf_url_still_works` + `test_static_route_cannot_escape_asset_root` | **PASS** |
| **TC-20** | `US-08.AC1, AC2, AC4` | Tìm kiếm & lọc đề thi `/api/assessments` theo `subject_id`, `lesson_id`, `type`, phân trang. | Trả đề thi active kèm đủ `question_count`, `duration_minutes`, `author_name`, `pass_score`. | `test_ac_1_7` + `test_subject_visibility_and_assessment_metadata` | **PASS** |
| **TC-21** | `US-08.AC3, AC4` | Anonymous gọi `GET /api/assessments` và `/api/assessments/<id>`. | Không lộ danh sách `questions`, đáp án đúng hay lời giải trong phản hồi công khai. | `test_subject_visibility_and_assessment_metadata` + `QA-10` | **PASS** |

### 2.3. Phân hệ F-03: Quản trị nội dung & Liên kết (`US-09..US-12`)

| Mã ca | Truy vết US / AC | Mô tả thao tác & dữ liệu đầu vào | Kết quả kỳ vọng | Ánh xạ kiểm chứng (`6cc3e2a`) | Kết quả |
|---|---|---|---|---|---|
| **TC-22** | `US-09.AC1, AC3, AC5` | Staff tạo tài liệu bằng `storage_path`, sửa tiêu đề (giữ nguồn cũ), rồi thay bằng `file_url`. | Tạo `201`, sửa tiêu đề giữ nguyên `storage_path`, đổi sang `file_url` tự đặt `storage_path=None`. | `test_admin_can_attach_and_replace_storage_source` | **PASS** |
| **TC-23** | `US-09.AC2` | Gửi 7 payload nguồn PDF không hợp lệ (traversal, sai bucket, cả 2 nguồn, không phải `.pdf`, thiếu nguồn). | Từ chối `400`, không tạo bản ghi lỗi trong DB. | `test_admin_rejects_invalid_source` (7 ca) | **PASS** |
| **TC-24** | `US-06.AC4; US-09.AC4` | Ẩn tài liệu (`DELETE`/`PATCH toggle-status`) hoặc ẩn môn học cha; học viên làm mới danh mục & gọi file. | Tài liệu biến mất khỏi `/api/materials`, gọi `/api/materials/<id>/file` trả `404`, bản ghi vẫn được lưu trữ trong DB. | `test_ac_1_8` + `test_ac_1_9` + `test_unavailable_content_never_signed` | **PASS** |
| **TC-25** | `US-10.AC1; US-25.AC1` | Tạo/cập nhật câu hỏi 4 đáp án (1 đúng), có `topic`, `difficulty`, `explanation`. | Lưu thành công, giữ đúng 1 đáp án đúng, cập nhật in-place không phá vỡ FK `AttemptAnswer`. | `test_admin_question_inplace_option_update_with_attempt_answer` | **PASS** |
| **TC-26** | `US-10.AC2` | Thử tạo câu hỏi có 3/5 đáp án, đáp án rỗng, 0 hoặc 2 đáp án đúng, độ khó `0`/`11`/`NaN`. | Từ chối nguyên tử (`400` / `IntegrityError`), không lưu câu hỏi lỗi. | `test_unique_correct_and_required_correct` + `test_numeric_difficulty_fractional_filter_and_bounds` | **PASS** |
| **TC-27** | `US-10.AC3, AC4` | Lọc câu hỏi quản trị theo môn/chủ đề/độ khó; học viên gọi chi tiết câu hỏi; ẩn câu hỏi. | Lọc đúng & phân trang ổn định; học viên nhận `403`; câu hỏi bị ẩn không phục vụ cho đề mới. | `test_filters_pagination_and_stable_order` + `test_role_permissions` | **PASS** |
| **TC-28** | `US-11.AC1, AC2, AC4` | Tạo/cập nhật đề thi với danh sách `question_items` có thứ tự & trọng số `points`, bật/tắt `is_active`. | Lưu đúng thứ tự, trọng số `points`, thời lượng, điểm đạt; đề tắt ẩn khỏi học viên. | `test_admin_assessment_detail_and_user_role_management` + `test_inactive_and_subject_counts` | **PASS** |
| **TC-29** | `US-11.AC2, AC3` | Thêm câu hỏi thuộc môn `S2` vào đề thi thuộc môn `S1`; gửi trùng `question_id` hoặc ID không tồn tại. | Bị từ chối `400` ("Tất cả câu hỏi trong đề thi phải thuộc cùng môn học với đề thi" — đã vá tại `6cc3e2a`). | `QA-06` | **PASS** |
| **TC-30** | `US-11.AC4; US-16.AC5` | Thử tạo đề thi đang hoạt động với `question_ids: []` (0 câu hỏi). | Hiện hệ thống vẫn cho phép `201` (nhưng chấm điểm an toàn không chia 0). Đang chờ chốt chính sách `D-02`. | `QA-07` (`OBS-01`) | **PARTIAL** |
| **TC-31** | `US-12.AC1..AC5` | Gán tài liệu `M1` vào bài học `L1`, thử gán chéo môn, xóa bài học đang liên kết. | Gán cùng môn thành công (`lesson_codes` khớp); gán chéo môn → `400`; xóa bài có liên kết chuyển `archived`. | `test_admin_material_lesson_link_and_toggle` | **PASS** |

### 2.4. Phân hệ F-04 & F-05: Quy trình Thi, Chấm điểm & Lịch sử (`US-13..US-19`)

| Mã ca | Truy vết US / AC | Mô tả thao tác & dữ liệu đầu vào | Kết quả kỳ vọng | Ánh xạ kiểm chứng (`6cc3e2a`) | Kết quả |
|---|---|---|---|---|---|
| **TC-32** | `US-13.AC1, AC4; US-15.AC1` | Học viên mở `GET /quiz?id=<id>` để bắt đầu làm bài. | Tạo 1 `Attempt` trạng thái `in_progress`, gán `user_id`, `start_time` chuẩn UTC và tính `deadline_iso` trên server. | `test_exam_autosave_resume_submit_and_history` | **PASS** |
| **TC-33** | `US-13.AC2; US-14.AC1, AC2` | Lưu 2 câu trả lời qua `/api/attempts/<id>/answers`, sau đó tải lại `/quiz?id=<id>`. | Mở lại đúng `attempt.id` cũ (không tạo mới), giữ nguyên đáp án đã chọn và thời gian còn lại. | `test_exam_autosave_resume_submit_and_history` + `test_ac_2_3` | **PASS** |
| **TC-34** | `US-14.AC1, AC3` | Mất kết nối khi chọn đáp án, lưu đệm `localStorage` và gửi đồng bộ hàng loạt (`answers: [...]`) khi online lại. | Hiển thị banner mất mạng, đồng bộ đủ 3/3 câu khi kết nối lại (`saved_count=3`), điểm nộp đạt `100.0%`. | `test_ac_2_1` + `test_ac_2_7` | **PASS** |
| **TC-35** | `US-04.AC3; US-13.AC3; US-18.AC4` | Học viên B hoặc giảng viên gửi lưu/nộp vào `attempt_id` của học viên A; học viên B mở `/quiz/results?attempt_id=<A>`. | Lưu/nộp hộ → `404`; học viên B xem kết quả A → `404` (staff được xem bài đã nộp theo nghiệp vụ). | `test_ac_2_3` + `test_ac_2_5` | **PASS** |
| **TC-36** | `US-15.AC1, AC2` | So sánh hạn nộp tính trên server (`start_time + duration_minutes`) với đồng hồ trình duyệt. | Deadline tính hoàn toàn trên server, tải lại trang không kéo dài thời gian làm bài. | `test_ac_2_3` | **PASS** |
| **TC-37** | `US-15.AC3` | Phiên thi quá hạn khi học viên đã đóng trình duyệt; sau đó mở lại hoặc admin gọi `/api/admin/overview`. | Server tự động chấm điểm các đáp án đã lưu trước hạn và chuyển `status='completed'`. | `test_expired_attempt_auto_submits` + `test_ac_2_4` | **PASS** |
| **TC-38** | `US-10.AC4; US-18.AC5` | Học viên hoàn tất bài thi 4 câu; sau đó admin ẩn (`DELETE`) câu hỏi Q1 rồi học viên xem lại `/quiz/results`. | Trang kết quả vẫn hiển thị đủ 4 câu hỏi lịch sử từ `AttemptAnswer` (đánh dấu `is_retired`, đã vá tại `6cc3e2a`). | `QA-09` | **PASS** |
| **TC-39** | `US-14.AC4; US-15.AC3, AC4; US-17.AC3` | Gửi đáp án sau khi bài đã nộp hoặc quá hạn 1 giây; gửi kèm đáp án trễ trong payload `/submit`. | Sau nộp → `409`; quá hạn 1s → từ chối lưu đáp án mới và tự chốt bài; payload trễ bị server bỏ qua. | `test_ac_2_3` + `test_ac_2_4` | **PASS** |
| **TC-40** | `US-16.AC1, AC3..AC5` | Nộp bài đúng 1/3 câu (`33.3%`) và kiểm tra tính toán server-side, trạng thái `is_passed` theo `pass_score=50`. | Server tự tính `correct_answers=1`, `score=33.3`, `is_passed=False`; mọi điểm giả từ client bị bỏ qua. | `test_exam_autosave_resume_submit_and_history` | **PASS** |
| **TC-41** | `US-16.AC1, AC3, AC5` | Đề thi trọng số `Q1=1, Q2=2, Q3=3, Q4=4`; làm đúng Q1 & Q4 (`5/10`). | Điểm tính đúng `50.0%` (1 chữ số thập phân), `is_passed=True`. | `QA-08` | **PASS** |
| **TC-42** | `US-13.AC3; US-16.AC2` | Lưu `selected_option_id` thuộc câu hỏi khác hoặc câu hỏi không thuộc đề thi. | API trả `400` và tầng DB chặn bằng Composite FK `(selected_option_id, question_id)`. | `test_selected_option_must_belong_to_question` + `app/library/routes.py` | **PASS** |
| **TC-43** | `US-17.AC1..AC3` | Gửi `POST /api/attempts/<id>/submit` hai lần liên tiếp cho cùng 1 `attempt_id`. | Lần 2 trả về nguyên kết quả cũ (`200`), không tạo trùng dòng `Attempt` hay đổi điểm. | `test_exam_autosave_resume_submit_and_history` + `test_ac_2_4` | **PASS** |
| **TC-44** | `US-18.AC1..AC4` | Mở `/quiz/results` khi bài đang `in_progress` vs khi đã `completed`. | Đang làm → `302` quay về `/quiz` (không lộ đáp án sớm); đã nộp → hiển thị điểm, tỷ lệ đúng/sai, số câu bỏ trống, thời gian làm và lời giải. | `test_ac_2_5` + `ui-results.png` | **PASS** |
| **TC-45** | `US-19.AC1..AC4` | Mở `/history`, gọi `/api/attempts` và `/api/attempts/summary` khi chưa có bài và khi đã có nhiều bài. | Trạng thái rỗng hiển thị thông báo rõ ràng; có bài hiển thị đúng lịch sử cá nhân, KPI tổng hợp và phân trang. | `test_ac_2_1` + `test_exam_autosave_resume_submit_and_history` + `ui-history.png` | **PASS** |

### 2.5. Phân hệ F-06, F-07, F-08: Sprint 3 — Thích ứng, Gợi ý & Thống kê nâng cao (`US-20..US-24`)

| Mã ca | Truy vết US / AC | Mô tả thao tác & dữ liệu đầu vào | Kết quả kỳ vọng | Ánh xạ kiểm chứng (`2d552da`) | Kết quả |
|---|---|---|---|---|---|
| **TC-46** | `US-20.AC1..AC4` | Giảng viên gắn/sửa `topic`, `lesson_ids`, `material_ids` cho đề thi; học viên xem `/api/assessments/<id>/resources`; tắt tài liệu bổ trợ. | Hiển thị đúng tài liệu bổ trợ mở được & chủ đề liên quan (`published`); tài liệu tắt & bài `archived` bị ẩn ngay; anonymous → `401`. | `test_assessment_classification_materials_related_topics_and_visibility` | **PASS** |
| **TC-47** | `US-21.AC1..AC4` | Kiểm tra `/api/practice/profile` khi chưa có lịch sử và sau chuỗi trả lời đúng/sai; kiểm tra kẹp biên `[1.0, 10.0]`. | Khởi đầu `5.0`, tăng khi đúng, giảm khi sai, kẹp chặt `[1.0, 10.0]`, hiển thị nhãn trình độ & số câu lịch sử. | `test_adaptive_practice_level_adjustment_no_repeat_and_exhaustion` + `QA-14` | **PASS** |
| **TC-48** | `US-22.AC1..AC4` | Khởi tạo `/api/practice/start` theo môn/bài/chủ đề, trả lời đúng/sai, làm đến cạn kho câu hỏi, kết thúc sớm và thi lại đề cố định `/quiz`. | Chọn câu gần trình độ nhất không lặp, cạn kho kết thúc `pool_exhausted`, thi cố định không thoái lui, học viên khác → `404`, bật CSRF → `400/201`. | `test_adaptive_practice_level_adjustment_no_repeat_and_exhaustion` + `QA-13` | **PASS** |
| **TC-49** | `US-23.AC1..AC5` | CRUD `LearningRule`; nộp bài yếu (kích hoạt rule), bài đúng 100% (`no_review_needed`), bài yếu môn trống (`no_matching_content`); học viên khác đọc gợi ý. | Gợi ý đúng tài liệu/bài luyện kèm lý do; xử lý đủ 3 trạng thái; chặn tiền tố nội bộ `__assessment_` & tài liệu khác môn (`400`); học viên khác → `404`. | `test_result_analysis_learning_rules_reasons_edge_cases_and_privacy` + `QA-14` | **PASS** |
| **TC-50** | `US-24.AC1..AC4` | Truy cập `/admin/analytics` & `/api/admin/analytics` với `admin`, `student` và anonymous; đối chiếu KPIs, phân bố điểm, ngân hàng câu hỏi & top câu/chủ đề sai. | Anonymous → `401`, student → `403`/`302`; khớp chính xác `started=3`, `completed=2`, `completion_rate=66.7%`, `avg=75.0`, 5 khoảng điểm, `hardest_questions` & `hardest_topics`. | `test_admin_analytics_metrics_distribution_hardest_items_and_rbac` + `QA-15` | **PASS** |
