# Đặc tả Ca kiểm thử Giao diện & Định tuyến (UI & Route Test Cases)

> **Ánh xạ Checklist:** Dòng **18 — UI test case** (Mục 8: Test)  
> **Commit kiểm chứng:** `2d552da` (Sprint 1–3)  
> **Phạm vi:** 13 file HTML template (`templates/*.html`, gồm `practice.html`), 7 file JavaScript ứng dụng (`js/*.js`, gồm `practice.js`), 11 route giao diện người dùng  
> **Kết quả:** **4/4 ca Pytest UI/Template PASS** · **7/7 kiểm tra cú pháp JS (`node --check`) PASS** · **28/28 ca kiểm thử giao diện & route thủ công PASS** (kèm 8 ảnh chụp thực tế Chrome Headless tại `tests/report/evidence/ui-*.png`)

---

## 1. Kiểm thử UI/Template Tự động (4 ca Pytest + 7 file JS Syntax Check)

| STT | Kiểm thử tự động | File | Hạng mục xác minh | Kết quả |
|---|---|---|---|---|
| 1 | `test_admin_pages_and_overview_access` | `tests/test_admin_and_exam.py` | Chuyển hướng `/admin` khi chưa đăng nhập hoặc là `student` (302); trả `200` chứa tiêu đề `VISE ADMIN` cho `admin`/`teacher` | **PASS** |
| 2 | `test_reader_uses_authorized_endpoint` | `tests/test_material_storage.py` | `/reading?id=<id>` trả `200`, nhúng đúng `/api/materials/<id>/file`, tuyệt đối không lộ `sb_secret_` hay `token=` trong HTML | **PASS** |
| 3 | `test_ac_2_1_ux_states_present_in_templates_and_scripts` | `tests/test_sprint_acceptance_criteria.py` | Kiểm tra đầy đủ phần tử UX trong HTML & JS: `autosave-status`, `offline-banner`, `submit-modal`, `timeout-overlay` (`/quiz`); thông báo trống `"Chưa có lịch sử làm bài"` (`/history`); lựa chọn `auditory` (`/register`); cơ chế `flushDirtyAnswers` & `offline` (`js/quiz.js`) | **PASS** |
| 4 | `test_ac_2_5_results_metrics_explanations_and_privacy` | `tests/test_sprint_acceptance_criteria.py` | Trang `/quiz/results` hiển thị đủ `"Tỷ lệ đúng / sai"`, `"Số câu bỏ trống"`, `"Thời gian làm bài"`, lời giải từng câu; chuyển hướng về `/quiz` nếu bài chưa nộp | **PASS** |
| 5 | `node --check js/*.js` | CI & QA Gate | Kiểm tra cú pháp 7 file JS: `admin.js`, `quiz.js`, `account.js`, `auth.js`, `library.js`, `main.js`, **`practice.js`** | **7/7 PASS** |

---

## 2. Bộ 28 Ca kiểm thử Giao diện & Route Thủ công (`UI-01..UI-28`)

### 2.1. Nhóm Xác thực & Trang chủ (`index.html`, `login.html`, `register.html`, `js/auth.js`)

| Mã ca | Route / Template | Thao tác kiểm thử | Kết quả kỳ vọng | Bằng chứng / Trạng thái |
|---|---|---|---|---|
| **UI-01** | `GET /` (`index.html`) | Truy cập trang chủ ở trạng thái chưa đăng nhập. | Hiển thị trang giới thiệu VISE, không lỗi 500 hay tài nguyên tĩnh bị hỏng. | **PASS** |
| **UI-02** | `GET /login` (`login.html`) | Kiểm tra bố cục form đăng nhập, trường Email, Mật khẩu, nút Đăng nhập và liên kết Đăng ký. | Form căn giữa, hiển thị rõ nhãn tiếng Việt, thẻ `<meta name="csrf-token">` tồn tại. | **PASS** ([`ui-login.png`](../report/evidence/ui-login.png)) |
| **UI-03** | `GET /login` (`js/auth.js`) | Nhập sai mật khẩu và bấm Đăng nhập. | Hiển thị thông báo lỗi tiếng Việt tại `#notice`, không reload mất trạng thái trang. | **PASS** |
| **UI-04** | `GET /register` (`register.html`) | Kiểm tra đủ 4 tùy chọn phong cách học (`visual`, `auditory`, `reading`, `kinesthetic`) và nhập 2 mật khẩu không khớp. | Có đủ 4 radio `dot-1..dot-4` (gồm `value="auditory"`); mật khẩu không khớp báo `"Hai mật khẩu chưa khớp."` ngay phía client. | **PASS** (`test_ac_2_1`) |
| **UI-05** | `GET /login` → Redirect | Đăng nhập bằng tài khoản `student` và bằng tài khoản `admin`/`teacher`. | `student` tự động chuyển hướng sang `/account`; `admin`/`teacher` tự động chuyển sang `/admin`. | **PASS** (`test_ac_1_6`) |

### 2.2. Nhóm Không gian học tập & Đọc tài liệu (`account.html`, `library.html`, `material_reader.html`, `js/account.js`)

| Mã ca | Route / Template | Thao tác kiểm thử | Kết quả kỳ vọng | Bằng chứng / Trạng thái |
|---|---|---|---|---|
| **UI-06** | `GET /account` (Anonymous) | Truy cập trực tiếp `/account` khi chưa đăng nhập. | Chuyển hướng `302` về `/login`. | **PASS** |
| **UI-07** | `GET /account` (`account.html`) | Đăng nhập học viên, mở `/account`. | Hiển thị tên học viên trên thanh điều hướng, nút `Đăng xuất` (`#logout-button`), liên kết `Tài liệu` và `Lịch sử làm bài`. | **PASS** ([`ui-account.png`](../report/evidence/ui-account.png)) |
| **UI-08** | `GET /account` (`js/account.js`) | Chọn môn học (`#subject-filter`), lọc theo bài học, tìm kiếm từ khóa (`#content-search`) và chuyển tab `#materials-tab` / `#assessments-tab` / `#history-tab`. | Tải đúng dữ liệu từ `/api/subjects`, `/api/lessons`, `/api/materials`, `/api/assessments`; phân trang hoạt động không lỗi console. | **PASS** |
| **UI-09** | `GET /reading?id=<id>` (`material_reader.html`) | Mở tài liệu PDF hợp lệ và mở ID không tồn tại / thiếu tham số `id`. | ID hợp lệ hiển thị khung đọc PDF nhúng `/api/materials/<id>/file` (không lộ token); thiếu `id` → `400`, không tồn tại → `404`. | **PASS** (`test_reader_uses_authorized_endpoint`) |
| **UI-10** | `POST /api/auth/logout` | Bấm nút `#logout-button` từ `/account` hoặc `/admin`. | Gửi `X-CSRF-Token`, xóa phiên thành công và quay về trang đăng nhập; bấm Back không truy cập lại dữ liệu riêng tư. | **PASS** (`QA-01`) |

### 2.3. Nhóm Giao diện Làm bài thi (`quiz.html`, `js/quiz.js`)

| Mã ca | Route / Template | Thao tác kiểm thử | Kết quả kỳ vọng | Bằng chứng / Trạng thái |
|---|---|---|---|---|
| **UI-11** | `GET /quiz?id=<id>` | Mở đề thi có công thức LaTeX (`$\lim_{x\to 0}\frac{\sin x}{x}$`). | MathJax 3 hiển thị công thức sắc nét, không hiện mã thô; hiển thị tiêu đề đề, môn học, thời lượng, điểm đạt. | **PASS** ([`ui-quiz.png`](../report/evidence/ui-quiz.png)) |
| **UI-12** | `GET /quiz?id=<id>` | Chọn đáp án, kiểm tra bộ điều hướng `#question-nav-grid`, thanh tiến độ `#answered-progress-bar` và nhãn `#autosave-status`. | Đổi màu nút câu hỏi sang trạng thái `Đã làm`, cập nhật tỷ lệ `X / N` và nhãn `✓ Đã lưu tự động`. | **PASS** ([`ui-quiz.png`](../report/evidence/ui-quiz.png)) |
| **UI-13** | `GET /quiz?id=<id>` | Chuyển đổi chế độ xem `Từng câu` / `Tất cả câu`, dùng phím tắt mũi tên `←`/`→`, phím `1–4` chọn A–D và nút `Đánh dấu`. | Giao diện phản hồi tức thì, đồng bộ trạng thái gắn cờ `flagged` trên lưới điều hướng. | **PASS** |
| **UI-14** | `GET /quiz?id=<id>` | Ngắt mạng trình duyệt (offline), chọn đáp án mới rồi kết nối lại. | Hiển thị `#offline-banner`, lưu tạm vào `localStorage` (`vise_attempt_<id>`), tự gọi `flushDirtyAnswers` khi có mạng trở lại. | **PASS** (`test_ac_2_1`, `test_ac_2_7`) |
| **UI-15** | `GET /quiz?id=<id>` | Bấm `Kiểm tra & Nộp bài` và kiểm tra lớp phủ hết giờ `#timeout-overlay`. | Mở modal xác nhận `#submit-modal` thống kê số câu đã làm/chưa làm; khi hết đồng hồ hiển thị `#timeout-overlay` và tự nộp bài. | **PASS** (`test_ac_2_1`) |

### 2.4. Nhóm Kết quả & Lịch sử làm bài (`results.html`, `history.html`)

| Mã ca | Route / Template | Thao tác kiểm thử | Kết quả kỳ vọng | Bằng chứng / Trạng thái |
|---|---|---|---|---|
| **UI-16** | `GET /quiz/results?attempt_id=<id>` | Mở trang kết quả ngay sau khi nộp bài. | Hiển thị vòng điểm (`66.7 ĐIỂM / 100`), huy hiệu `ĐẠT YÊU CẦU` / `CHƯA ĐẠT`, 5 thẻ chỉ số (`Số câu đúng`, `Tỷ lệ đúng / sai`, `Số câu bỏ trống`, `Thời gian làm bài`, `Điểm sàn yêu cầu`). | **PASS** ([`ui-results.png`](../report/evidence/ui-results.png)) |
| **UI-17** | `GET /quiz/results?attempt_id=<id>` | Sử dụng bộ lọc câu hỏi (`Tất cả`, `Làm đúng`, `Làm sai`, `Chưa làm`) và xem lời giải. | Lọc đúng danh sách thẻ `#review-q<n>`, hiển thị rõ đáp án đã chọn, đáp án đúng và lời giải MathJax. | **PASS** ([`ui-results.png`](../report/evidence/ui-results.png)) |
| **UI-18** | `GET /history` (trống) | Mở `/history` với tài khoản học viên chưa làm bài nào. | Hiển thị trạng thái rỗng `"Chưa có lịch sử làm bài"` rõ ràng kèm lời kêu gọi vào kho học tập. | **PASS** (`test_ac_2_1`) |
| **UI-19** | `GET /history` (có dữ liệu) | Mở `/history` khi có cả bài `Đang làm dở` và bài đã nộp; thử lọc theo môn học và trạng thái. | Hiển thị 4 KPI (`Tổng số bài đã làm`, `Điểm trung bình`, `Tỷ lệ đạt`, `Điểm cao nhất`); bài đang làm hiện nút `Tiếp tục làm`, bài đã nộp hiện `Xem lại bài làm` & `Làm lại`. | **PASS** ([`ui-history.png`](../report/evidence/ui-history.png)) |

### 2.5. Nhóm Cổng quản trị VISE Admin (`admin_dashboard.html`, `js/admin.js`, `asset/admin.css`)

| Mã ca | Route / Template | Thao tác kiểm thử | Kết quả kỳ vọng | Bằng chứng / Trạng thái |
|---|---|---|---|---|
| **UI-20** | `GET /admin` (RBAC Redirect) | Truy cập `/admin` với vai trò Anonymous và `student`. | Anonymous → `302 /login`; `student` → `302 /account`. | **PASS** (`test_admin_pages_and_overview_access`) |
| **UI-21** | `GET /admin` (Dashboard Tổng quan) | Đăng nhập `admin`, mở tab `Tổng quan`. | Hiển thị 4 thẻ KPI, biểu đồ đường `Lượt làm bài 7 ngày gần nhất` (Chart.js), biểu đồ donut `Phân bố kết quả`, bảng `Phân bố nội dung theo môn` và `Lượt làm bài gần đây`. | **PASS** ([`ui-admin.png`](../report/evidence/ui-admin.png)) |
| **UI-22** | `GET /admin` (Quản lý nội dung) | Chuyển qua các mục Sidebar: `Môn học & Bài học`, `Tài liệu PDF`, `Ngân hàng câu hỏi`, `Đề thi & Bài test`, `Lịch sử làm bài`, `Người dùng`. | Các bảng tải dữ liệu qua API `/api/admin/*`, hỗ trợ tìm kiếm thanh trên cùng (`#topbar-search-input`), nút thu gọn sidebar (`#sidebar-collapse-btn`) và nút `Xuất báo cáo CSV`. | **PASS** ([`ui-admin.png`](../report/evidence/ui-admin.png)) |
| **UI-23** | `GET /admin` (Role UI) | Đăng nhập bằng tài khoản `teacher` so với `admin` ở mục `Người dùng`. | `teacher` xem được nội dung giảng dạy; thao tác đổi vai trò người dùng bị chặn ở API (`403`), chỉ `admin` thực hiện được. | **PASS** (`test_admin_assessment_detail_and_user_role_management`) |
| **UI-24** | Static Security (`/static/...`) | Thử truy cập tệp ngoài danh mục cho phép (`/static/asset/../config.py`, `/static/pdf/../../config.py`). | Trả về `404 Not Found`, không cho phép duyệt tệp ngoài 6 thư mục tĩnh hợp lệ. | **PASS** (`test_static_route_cannot_escape_asset_root`) |

### 2.6. Nhóm Giao diện Sprint 3 (`practice.html`, `js/practice.js`, `results.html`, `admin_dashboard.html`)

| Mã ca | Route / Template | Thao tác kiểm thử | Kết quả kỳ vọng | Bằng chứng / Trạng thái |
|---|---|---|---|---|
| **UI-25** | `GET /practice` (`practice.html`, `js/practice.js`) | Học viên mở `/practice?subject_id=1`, kiểm tra bộ chọn Môn/Bài học/Chủ đề/Số câu và thẻ trình độ hiện tại. | Hiển thị trình độ ước lượng hiện tại (`5.22 / 10 · Trung bình`), số câu hỏi khả dụng và nút `Bắt đầu luyện tập thích ứng`. | **PASS** ([`ui-practice.png`](../report/evidence/ui-practice.png)) |
| **UI-26** | `GET /quiz/results?attempt_id=<id>` (`results.html`) | Mở trang kết quả bài thi có chủ đề sai khớp `LearningRule`. | Hiển thị khối `Phân tích kết quả & Gợi ý ôn tập`: nhãn chủ đề yếu/mạnh, lời khuyên theo quy tắc, thẻ tài liệu ôn tập (`Mở tài liệu`), nút `Luyện tập ngay` và danh sách `Chủ đề liên quan`. | **PASS** ([`ui-results.png`](../report/evidence/ui-results.png)) |
| **UI-27** | `GET /admin/analytics` (`admin_dashboard.html`, `js/admin.js`) | Quản trị mở `/admin/analytics`, kiểm tra 4 thẻ KPI, 2 biểu đồ và 2 bảng xếp hạng câu hỏi/chủ đề sai. | Hiển thị đủ lượt bắt đầu/hoàn thành, tỷ lệ hoàn thành (`66.7%`), phân bố điểm 5 khoảng (Chart.js), tình hình sử dụng ngân hàng câu hỏi và bảng top sai có MathJax. | **PASS** ([`ui-admin-analytics.png`](../report/evidence/ui-admin-analytics.png)) |
| **UI-28** | `GET /admin` (Tab `Quy tắc gợi ý` & Phân loại đề thi) | Kiểm tra mục sidebar `Quy tắc gợi ý` và form gắn `topic`/`lesson_ids`/`material_ids` của đề thi. | Tải danh sách `/api/admin/learning-rules`, hỗ trợ CRUD quy tắc và gắn tài liệu bổ trợ cùng môn. | **PASS** (`test_sprint3_features.py`, [`ui-admin-analytics.png`](../report/evidence/ui-admin-analytics.png)) |
