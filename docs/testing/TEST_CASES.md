# Danh mục Ca Kiểm thử (Test Cases Specification)

Tài liệu này thống kê toàn bộ **120 ca kiểm thử** của dự án **Adaptive Exam and Learn (VISE)**, bao gồm:
- **100 ca kiểm thử tự động (`pytest --collect-only` = 100 tests)** trong thư mục `tests/`, được phân loại rõ theo đúng bản chất kiểm thử (không trùng lặp):
  - **Functional Test Cases**: **58** ca tự động
  - **Integration Test Cases**: **38** ca tự động
  - **UI Test Cases (Automated)**: **4** ca tự động
- **UI Test Cases (Manual Specification)**: **20** ca kiểm thử giao diện trực quan (`UI-01..UI-20`) trên 8 màn hình người dùng và quản trị.
- Tổng số **UI Test Cases** = `4 + 20` = **24** ca.

---

## 1. Functional Test Cases (58 ca tự động — 58/58 Pass)

Kiểm thử logic nghiệp vụ, API endpoints, phân quyền RBAC, bộ lọc/tìm kiếm, validation dữ liệu và chấm điểm.

| Mã nhóm | File nguồn (`tests/`) | Tên hàm / Bộ tham số kiểm thử | Số ca | Mục tiêu kiểm chứng |
| --- | --- | --- | :---: | --- |
| `FUNC-01..09` | `tests/test_deva.py` | `test_role_permissions[path x role]` (3 API admin × 3 role `admin`, `teacher`, `student`) | 9 | Admin/Teacher nhận `200`, Student bị chặn `403` trên `/api/admin/questions`, `/materials`, `/assessments` |
| `FUNC-10` | `tests/test_deva.py` | `test_anonymous_and_forged_role` | 1 | Người dùng ẩn danh nhận `401`, giả mạo session role không vượt qua được kiểm tra quyền |
| `FUNC-11` | `tests/test_deva.py` | `test_question_detail_and_flask_login_session` | 1 | Xem chi tiết câu hỏi và đồng bộ phiên đăng nhập Flask-Login |
| `FUNC-12` | `tests/test_deva.py` | `test_filters_pagination_and_stable_order` | 1 | Lọc theo môn, độ khó, phân trang và thứ tự sắp xếp ổn định |
| `FUNC-13..19` | `tests/test_deva.py` | `test_bad_filters[query]` (`page=0`, `page=no`, `limit=101`, `limit=-1`, `subject_id=x`, `difficulty=unknown`, `include_inactive=maybe`) | 7 | Trả về `400 Bad Request` rõ ràng khi tham số truy vấn sai định dạng/ngoài biên |
| `FUNC-20..21` | `tests/test_deva.py` | `test_inactive_and_subject_counts[materials, assessments]` | 2 | Ẩn nội dung `is_active=False` với người học và đếm đúng số lượng theo môn |
| `FUNC-22` | `tests/test_deva.py` | `test_subject_visibility_and_assessment_metadata` | 1 | Ẩn toàn bộ tài liệu/đề thi thuộc môn bị khóa; API đề thi công khai không lộ câu hỏi/đáp án |
| `FUNC-23` | `tests/test_deva.py` | `test_accent_insensitive_search_and_literal_wildcard` | 1 | Tìm kiếm tiếng Việt không dấu (`unaccent`) và escape ký tự `%`, `_` |
| `FUNC-24` | `tests/test_deva.py` | `test_unique_correct_and_required_correct` | 1 | Bắt buộc câu hỏi có đúng 4 phương án và duy nhất 1 đáp án đúng |
| `FUNC-25` | `tests/test_deva.py` | `test_selected_option_must_belong_to_question` | 1 | Chặn chọn `option_id` của câu hỏi khác |
| `FUNC-26` | `tests/test_deva.py` | `test_invalid_role_and_email_case` | 1 | Chuẩn hóa email chữ thường và từ chối vai trò ngoài `student/teacher/admin` |
| `FUNC-27..32` | `tests/test_deva.py` | `test_numeric_difficulty_rejects_invalid_filter[0, 11, NaN, Infinity, easy, true]` | 6 | Từ chối giá trị độ khó ngoài khoảng `[1, 10]` hoặc phi số |
| `FUNC-33` | `tests/test_deva.py` | `test_numeric_difficulty_fractional_filter_and_bounds` | 1 | Hỗ trợ độ khó số thập phân (VD `5.5`) và lọc biên chính xác |
| `FUNC-34` | `tests/test_material_storage.py` | `test_anonymous_cannot_sign` | 1 | Chặn người dùng chưa đăng nhập lấy URL file tài liệu (`401`) |
| `FUNC-35..37` | `tests/test_material_storage.py` | `test_active_content_available_to_authenticated_roles[admin, teacher, student]` | 3 | Cho phép cả 3 vai trò đã đăng nhập mở tài liệu đang hoạt động |
| `FUNC-38..40` | `tests/test_material_storage.py` | `test_unavailable_content_never_signed[material, subject, missing]` | 3 | Trả `404` và tuyệt đối không ký URL khi tài liệu/môn học bị ẩn hoặc không tồn tại |
| `FUNC-41` | `tests/test_material_storage.py` | `test_student_cannot_attach_storage_source` | 1 | Học viên không được quyền gắn/sửa nguồn lưu trữ tài liệu (`403`) |
| `FUNC-42..48` | `tests/test_material_storage.py` | `test_admin_rejects_invalid_source[body0..body6]` | 7 | Chặn path traversal (`../`), sai bucket, đuôi khác `.pdf` hoặc khai báo nguồn rỗng |
| `FUNC-49` | `tests/test_material_storage.py` | `test_static_route_cannot_escape_asset_root` | 1 | Chặn tấn công leo thư mục qua static asset route |
| `FUNC-50` | `tests/test_admin_and_exam.py` | `test_admin_subject_and_lesson_crud` | 1 | Admin/Teacher tạo, sửa, đổi trạng thái môn học và bài học |
| `FUNC-51` | `tests/test_admin_and_exam.py` | `test_admin_material_lesson_link_and_toggle` | 1 | Gắn tài liệu vào nhiều bài học cùng môn và bật/tắt hiển thị |
| `FUNC-52` | `tests/test_admin_and_exam.py` | `test_admin_question_inplace_option_update_with_attempt_answer` | 1 | Cập nhật câu hỏi/đáp án tại chỗ khi câu hỏi đã từng có học viên làm bài |
| `FUNC-53` | `tests/test_admin_and_exam.py` | `test_admin_assessment_detail_and_user_role_management` | 1 | Quản trị chi tiết đề thi và phân quyền chỉ `admin` đổi được role người dùng |
| `FUNC-54` | `tests/test_admin_and_exam.py` | `test_expired_attempt_auto_submits` | 1 | Tự động chấm điểm và chốt trạng thái `completed` cho bài thi quá hạn thời gian |
| `FUNC-55` | `tests/test_sprint_acceptance_criteria.py` | `test_ac_1_6_auth_register_login_role_redirect_and_password_hash` | 1 | Đăng ký, đăng nhập, hash mật khẩu và trả `redirect_url` đúng theo role |
| `FUNC-56` | `tests/test_sprint_acceptance_criteria.py` | `test_ac_1_7_library_search_subject_lesson_filter_metadata_and_pagination` | 1 | Tìm kiếm kho tài liệu theo từ khóa, môn, bài học, độ khó kèm metadata đầy đủ |
| `FUNC-57` | `tests/test_sprint_acceptance_criteria.py` | `test_ac_1_8_admin_teacher_crud_and_rbac` | 1 | Nghiệm thu tổng thể CRUD của Admin/Teacher và chặn quyền Student |
| `FUNC-58` | `tests/test_sprint_acceptance_criteria.py` | `test_ac_2_5_results_metrics_explanations_and_privacy` | 1 | Trang kết quả hiển thị điểm, câu đúng/sai/bỏ trống, lời giải thích và chặn học viên khác xem (`404`) |

---

## 2. UI Test Cases (24 ca = 4 ca tự động + 20 ca đặc tả giao diện — 24/24 Pass)

### 2.1. Ca kiểm thử UI tự động trong `pytest` (4 ca)
| Mã ca | File nguồn (`tests/`) | Tên hàm kiểm thử | Màn hình | Mục tiêu kiểm chứng |
| --- | --- | --- | --- | --- |
| `UI-AUTO-01` | `tests/test_admin_and_exam.py` | `test_admin_pages_and_overview_access` | `/admin` | Kiểm tra redirect/truy cập trang quản trị HTML theo vai trò và tải dữ liệu Dashboard Overview |
| `UI-AUTO-02` | `tests/test_sprint_acceptance_criteria.py` | `test_ac_2_1_ux_states_present_in_templates_and_scripts` | `/account`, `/quiz`, `/quiz/results` | Kiểm tra đầy đủ các phần tử DOM trạng thái UX (loading, empty state, error banner, đồng hồ, modal nộp bài) |
| `UI-AUTO-03` | `tests/test_material_storage.py` | `test_reader_uses_authorized_endpoint` | `/reading` | Trình đọc PDF nhúng đúng endpoint có xác thực `/api/materials/<id>/file` thay vì lộ link gốc |
| `UI-AUTO-04` | `tests/test_material_storage.py` | `test_legacy_pdf_url_still_works` | `/reading` | Trình đọc PDF tương thích ngược với tham số đường dẫn PDF tĩnh |

### 2.2. Ca kiểm thử UI đặc tả trên trình duyệt (20 ca: `UI-01..UI-20`)
| Mã ca | Màn hình / Route | Thao tác kiểm thử | Kết quả mong đợi | Trạng thái |
| --- | --- | --- | --- | :---: |
| `UI-01` | `/login` | Mở form Đăng nhập / chuyển tab Đăng ký, bỏ trống hoặc nhập sai định dạng email | Hiển thị thông báo lỗi trực quan tại form, nút submit khóa chống bấm đúp khi đang gửi | Pass |
| `UI-02` | `/login` | Đăng nhập bằng tài khoản `student` so với tài khoản `admin`/`teacher` | `student` điều hướng về `/account`; `admin`/`teacher` điều hướng về `/admin` | Pass |
| `UI-03` | `/account` | Thanh điều hướng & chuyển tab giữa Tài liệu, Đề thi, Lịch sử làm bài và nút `Luyện tập thích ứng` | Tab active đổi mượt, giữ trạng thái lọc theo `?subject_id=` hoặc `?lesson_id=` trên URL | Pass |
| `UI-04` | `/account` | Nhập từ khóa không dấu vào ô tìm kiếm, lọc theo Môn học, Bài học, Độ khó | Hiển thị skeleton/loading khi tải và render thẻ tài liệu kèm badge độ khó, môn học | Pass |
| `UI-05` | `/account` | Lọc tổ hợp không có kết quả khớp | Hiển thị khối Empty State rõ ràng kèm gợi ý xóa bộ lọc, không vỡ bố cục | Pass |
| `UI-06` | `/account` | Quan sát thẻ Đề thi đã được phân loại ở Sprint 3 | Hiển thị badge chủ đề (`topic`), link mở nhanh tài liệu bổ trợ và chip chủ đề liên quan | Pass |
| `UI-07` | `/reading?id=<id>` | Mở tài liệu PDF từ kho học tập hoặc từ đề thi | Khung đọc PDF tải đúng tài liệu, thanh tiêu đề hiển thị tên tài liệu và nút quay lại | Pass |
| `UI-08` | `/quiz?id=<id>` | Màn hình làm bài thi: kiểm tra khối giới thiệu đề thi & bảng điều hướng câu hỏi (Question Palette) | Hiển thị thời lượng, điểm đạt, tài liệu bổ trợ/chủ đề liên quan; bấm số câu cuộn/chuyển đúng câu | Pass |
| `UI-09` | `/quiz?id=<id>` | Chọn đáp án và bấm nút "Đánh dấu xem lại" (Flag) | Ô số câu trên bảng điều hướng đổi màu trạng thái Đã trả lời / Đã gắn cờ ngay lập tức | Pass |
| `UI-10` | `/quiz?id=<id>` | Quan sát trạng thái tự động lưu đáp án và đồng hồ đếm ngược khi còn dưới 5 phút / 1 phút | Nhãn trạng thái báo "Đã lưu...", đồng hồ chuyển màu cảnh báo vàng/đỏ nhấp nháy khi sắp hết giờ | Pass |
| `UI-11` | `/quiz?id=<id>` | Bấm nút "Nộp bài" khi vẫn còn câu chưa trả lời hoặc câu gắn cờ | Modal xác nhận hiển thị chính xác số câu Đã làm / Chưa làm / Đánh dấu kèm chip nhảy nhanh tới câu trống | Pass |
| `UI-12` | `/practice` | Chọn Môn học, Bài học, Chủ đề và số câu mục tiêu trên màn Luyện tập thích ứng | Badge trình độ ước lượng (`X.X/10` + hạng Cơ bản/Trung bình/Khá/Nâng cao) và số câu khả dụng cập nhật động | Pass |
| `UI-13` | `/practice` | Trả lời 1 câu hỏi trong phiên luyện tập thích ứng | Khóa chọn lại câu hiện tại, tô xanh/đỏ đáp án đúng/sai, hiện giải thích chi tiết và biến động trình độ (`+Δ` / `-Δ`) | Pass |
| `UI-14` | `/practice` | Bấm "Kết thúc phiên sớm" hoặc làm tới khi hết câu phù hợp | Hiển thị thông báo hoàn tất/cạn câu rõ ràng và chuyển sang trang kết quả chi tiết | Pass |
| `UI-15` | `/quiz/results` | Xem trang kết quả sau khi nộp đề thi cố định hoặc phiên thích ứng | Hiển thị điểm `%`, Đạt/Chưa đạt, thời gian làm, xem lại từng câu kèm giải thích và công thức MathJax | Pass |
| `UI-16` | `/quiz/results` | Kiểm tra khối "Phân tích kết quả & Gợi ý ôn tập" ở 3 trường hợp (yếu / đạt 100% / môn chưa có học liệu) | Hiển thị đúng thẻ tỷ lệ theo chủ đề, lời khuyên `LearningRule`, lý do gợi ý hoặc banner `no_review_needed` / `no_matching_content` | Pass |
| `UI-17` | `/admin` | Kiểm tra Sidebar quản trị SB Admin 2, thu gọn sidebar desktop & mở drawer trên màn hình mobile | Hiển thị đúng bộ icon chuẩn FontAwesome, đóng/mở mượt, menu avatar góc phải mở Hồ sơ & Đăng xuất | Pass |
| `UI-18` | `/admin#questions` & `#assessments` | Mở modal Tạo câu hỏi (nhập công thức `$...$`) và modal Tạo đề thi | Khung xem trước LaTeX render trực tiếp; modal đề thi chọn/sắp xếp câu hỏi, nhập `topic`, tích chọn bài học & tài liệu bổ trợ | Pass |
| `UI-19` | `/admin#rules` | Mở tab "Quy tắc gợi ý", thêm/sửa/xóa `LearningRule` theo môn học | Dropdown tài liệu đích tự lọc theo môn đã chọn; lưu và cập nhật bảng phân trang ngay lập tức | Pass |
| `UI-20` | `/admin/analytics` | Mở trực tiếp `/admin/analytics` và lọc theo Môn học / Đề thi | Tự mở tab Thống kê học tập, cập nhật 4 thẻ KPI, biểu đồ cột Phân bố điểm, biểu đồ tròn Ngân hàng câu hỏi & 2 bảng tỷ lệ sai cao nhất | Pass |

---

## 3. Integration Test Cases (38 ca tự động — 38/38 Pass)

Kiểm thử tích hợp giữa Flask API, SQLAlchemy ORM, Ràng buộc toàn vẹn CSDL, CLI nạp dữ liệu Excel, dịch vụ ký lưu trữ đám mây và các luồng trạng thái phức hợp.

| Mã nhóm | File nguồn (`tests/`) | Tên hàm / Bộ tham số kiểm thử | Số ca | Mục tiêu kiểm chứng tích hợp |
| --- | --- | --- | :---: | --- |
| `INT-01` | `tests/test_deva.py` | `test_seed_repeatable_and_passwords_hashed` | 1 | Chạy lặp `seed_demo` nhiều lần idempotent trên DB, không nhân bản bản ghi, mật khẩu lưu dạng hash |
| `INT-02` | `tests/test_deva.py` | `test_import_repeatability_and_sequences` | 1 | Nạp dữ liệu từ workbook Excel nhiều lần và đồng bộ bộ đếm sequence khóa chính PostgreSQL |
| `INT-03` | `tests/test_deva.py` | `test_import_rejects_invalid_difficulty_atomically` | 1 | Giao dịch (transaction) rollback nguyên tử toàn bộ đợt import khi có dòng sai độ khó |
| `INT-04` | `tests/test_deva.py` | `test_import_plaintext_rejected_and_private_users_opt_in` | 1 | Chặn nạp mật khẩu dạng plaintext từ file import và kiểm soát cờ nạp tài khoản |
| `INT-05` | `tests/test_deva.py` | `test_import_conflict_does_not_overwrite` | 1 | Xử lý xung đột dữ liệu khi import mà không ghi đè mất dữ liệu hiện hành |
| `INT-06` | `tests/test_deva.py` | `test_seed_cli_requires_passwords_and_repeats` | 1 | Kiểm thử lệnh Flask CLI `seed-demo` với biến môi trường và tính lặp lại |
| `INT-07` | `tests/test_deva.py` | `test_extensions_and_models` | 1 | Khởi tạo Flask app + SQLAlchemy metadata khớp đúng lược đồ 13 bảng chuẩn |
| `INT-08..10` | `tests/test_deva.py` | `test_database_reset_guard[uri_pair_1..3]` | 3 | Chốt chặn an toàn từ chối xóa DB nếu trùng `DATABASE_URL`, khác tên `exam_test` hoặc không phải PostgreSQL |
| `INT-11` | `tests/test_deva.py` | `test_test_reset_requires_acknowledgement` | 1 | Chặn truncate DB test nếu thiếu biến xác nhận `ALLOW_TEST_DB_RESET=yes` |
| `INT-12` | `tests/test_deva.py` | `test_successful_hash_import_and_sequence_after_explicit_id` | 1 | Import bản ghi có ID tường minh và tự căn chỉnh sequence cho lần `INSERT` kế tiếp |
| `INT-13` | `tests/test_material_storage.py` | `test_admin_can_attach_and_replace_storage_source` | 1 | Tích hợp Admin API chuyển đổi qua lại giữa `file_url` truyền thống và cặp `(storage_bucket, storage_path)` |
| `INT-14..17` | `tests/test_material_storage.py` | `test_database_enforces_complete_file_location[changes0..3]` | 4 | Ràng buộc `CheckConstraint` ở tầng CSDL từ chối bản ghi thiếu nửa cặp bucket/path hoặc không có nguồn file |
| `INT-18` | `tests/test_material_storage.py` | `test_signer_encodes_path_and_uses_bounded_expiry` | 1 | Tích hợp bộ ký Supabase Storage mã hóa URL an toàn và giới hạn thời gian sống (`expiresIn`) |
| `INT-19..23` | `tests/test_material_storage.py` | `test_signer_rejects_invalid_upstream_urls[signed0..4]` | 5 | Chặn phản hồi upstream độc hại (open redirect sang domain lạ, sai bucket, URL rỗng) |
| `INT-24` | `tests/test_material_storage.py` | `test_transport_uses_server_key_only_in_apikey_header` | 1 | Đảm bảo `SUPABASE_SERVICE_ROLE_KEY` chỉ truyền qua header server-to-server, không rò rỉ ra URL client |
| `INT-25..26` | `tests/test_material_storage.py` | `test_upstream_failure_does_not_leak_details[URLError, HTTPError]` | 2 | Khi Supabase lỗi mạng/`403`, hệ thống ẩn chi tiết nhạy cảm và trả thông báo an toàn |
| `INT-27` | `tests/test_material_storage.py` | `test_missing_storage_configuration` | 1 | Xử lý an toàn (`503`) khi thiếu cấu hình biến môi trường Storage |
| `INT-28` | `tests/test_material_storage.py` | `test_render_connection_url_uses_installed_driver` | 1 | Chuẩn hóa chuỗi kết nối `postgres://` của Render sang driver `postgresql+psycopg://` |
| `INT-29` | `tests/test_admin_and_exam.py` | `test_exam_autosave_resume_submit_and_history` | 1 | Tích hợp trọn vòng đời thi: mở đề → autosave đáp án → tải lại khôi phục → nộp bài → ghi nhận lịch sử |
| `INT-30` | `tests/test_sprint_acceptance_criteria.py` | `test_ac_1_4_erd_models_and_relationships` | 1 | Kiểm chứng khóa ngoại tổ hợp (`LessonMaterial`, `QuestionLesson`) chặn liên kết chéo môn học ở tầng DB |
| `INT-31` | `tests/test_sprint_acceptance_criteria.py` | `test_ac_1_9_end_to_end_admin_update_reflected_to_learner` | 1 | Tích hợp Admin tạo/ẩn học liệu & đề thi phản ánh tức thời sang API và giao diện Học viên |
| `INT-32` | `tests/test_sprint_acceptance_criteria.py` | `test_ac_2_3_exam_ownership_reload_persistence_and_locked_after_submit_or_timeout` | 1 | Ràng buộc quyền sở hữu lượt thi, giữ nguyên đồng hồ khi F5 và khóa cứng đáp án sau khi nộp/hết giờ |
| `INT-33` | `tests/test_sprint_acceptance_criteria.py` | `test_ac_2_4_submit_autosubmit_closed_page_server_grading_and_idempotency` | 1 | Chấm điểm server-side khi học viên đóng trình duyệt quá giờ và đảm bảo nộp lặp nhiều lần vẫn idempotent |
| `INT-34` | `tests/test_sprint_acceptance_criteria.py` | `test_ac_2_7_batch_resync_after_offline_and_history_accuracy` | 1 | Đồng bộ hàng loạt đáp án sau khi khôi phục kết nối mạng và đối khớp thống kê lịch sử cá nhân |
| `INT-35` | `tests/test_sprint3_features.py` | `test_adaptive_practice_level_adjustment_no_repeat_and_exhaustion` | 1 | Tích hợp engine thích ứng: chọn câu gần level, tăng/giảm độ khó, không lặp câu, tự chốt khi cạn kho câu, giữ độc lập với `/quiz` |
| `INT-36` | `tests/test_sprint3_features.py` | `test_assessment_classification_materials_related_topics_and_visibility` | 1 | Tích hợp phân loại đề thi, gắn bài học & tài liệu bổ trợ, lọc đề theo bài học và ẩn tức thì khi tài liệu bị khóa |
| `INT-37` | `tests/test_sprint3_features.py` | `test_result_analysis_learning_rules_reasons_edge_cases_and_privacy` | 1 | Tích hợp CRUD `LearningRule` → chấm bài → sinh gợi ý kèm lý do, xử lý 2 ca biên (`100%` & thiếu học liệu) và bảo mật `404` giữa các học viên |
| `INT-38` | `tests/test_sprint3_features.py` | `test_admin_analytics_metrics_distribution_hardest_items_and_rbac` | 1 | Tích hợp tổng hợp số liệu thống kê KPI, 5 khoảng điểm, độ phủ ngân hàng câu hỏi, top câu/chủ đề sai nhiều nhất và RBAC |
