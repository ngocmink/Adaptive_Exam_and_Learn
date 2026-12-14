# Product Backlog — VISE (Adaptive Exam and Learn)

Project: **VISE (Adaptive Exam and Learn)** · Nhóm 18  
Nguồn tham chiếu:
- Kế hoạch dự án: [172880 - Agile_Project_Plan - Nhóm 18.xlsx](172880%20-%20Agile_Project_Plan%20-%20Nh%C3%B3m%2018.xlsx) (WBS `1.1` → `3.8`)
- Bài toán nghiệp vụ & Tầm nhìn sản phẩm: [01_BUSINESS_PROBLEM.md](requirements/01_BUSINESS_PROBLEM.md)
- Danh mục [25 User Stories (`US-01`..`US-25`)](requirements/02_USER_STORIES.md), [8 Functions & 22 Use Cases (`F-01`..`F-08`)](requirements/05_FUNCTIONS_AND_USE_CASES.md) và [Ma trận truy vết AC–Test](requirements/06_AC_TEST_TRACEABILITY.md) trên `main`

---

## 1. Tổng quan & Đối soát Story Points

Tổng dung lượng phát triển cam kết qua 3 Sprint là **119 Story Points (SP)**, phân bổ trên **25 Product Backlog Items (`PBI-01`..`PBI-25`)** tương ứng 1–1 với 25 User Stories (`US-01`..`US-25`). Điểm Story Points của mỗi PBI đã bao gồm toàn bộ nỗ lực kỹ thuật liên quan (phân tích, UI/UX, kiến trúc/DB, lập trình FE/BE và kiểm thử QA) nhằm khớp chính xác tổng điểm trong Agile Project Plan.

### Phân bổ theo Sprint

| Sprint | Chủ đề | Thời gian | Số lượng PBI | Tổng Story Points | Trạng thái tổng thể |
|---|---|---|---:|---:|---|
| **Sprint 1** | Foundation (Xác thực, Kho học liệu PDF, CRUD quản trị) | Tuần 10–12 | 11 PBI | **41 SP** | Done |
| **Sprint 2** | Core Flow người học (Thi trực tuyến, Chấm điểm, Kết quả & Lịch sử) | Tuần 13–14 | 9 PBI | **42 SP** | Done |
| **Sprint 3** | Học thích ứng & Hoàn thiện hệ thống (Adaptive, Gợi ý ôn tập, Thống kê) | Tuần 15–16 | 5 PBI | **36 SP** | Done (chờ UAT/bảo vệ Tuần 16) |
| **Tổng cộng** | **3 Sprints (WBS 1.1 → 3.8)** | **Tuần 10–16** | **25 PBI** | **119 SP** | **25/25 PBI đã triển khai trên `main`** |

### Phân bổ theo độ ưu tiên (MoSCoW)

| Độ ưu tiên | Ý nghĩa | Số lượng PBI | Tổng Story Points | Tỷ trọng |
|---|---|---:|---:|---:|
| **Must** | Bắt buộc phải có để đạt mục tiêu cốt lõi của sản phẩm VISE | 19 PBI | 90 SP | 75.6% |
| **Should** | Quan trọng, nâng cao trải nghiệm và chất lượng vận hành | 4 PBI | 19 SP | 16.0% |
| **Could** | Giá trị gia tăng khi hoàn thiện sản phẩm, có thể linh hoạt phạm vi chi tiết | 2 PBI | 10 SP | 8.4% |
| **Tổng cộng** | | **25 PBI** | **119 SP** | **100%** |

---

## 2. Danh sách Product Backlog (`PBI-01`..`PBI-25`)

> **Quy ước trạng thái:**
> - **Done**: Đã triển khai trên nhánh `main` và có mã kiểm thử / bằng chứng nghiệm thu kèm theo (Sprint 1–2 đã sửa lỗi QA tại commit `6cc3e2a`; Sprint 3 đã triển khai và kiểm thử tại commit `2d552da`).

| Mã PBI | User Story | Tên hạng mục | Epic / Function | WBS tham chiếu | Độ ưu tiên | Story Points | Sprint dự kiến | Trạng thái |
|---|---|---|---|---|---|---:|---|---|
| **PBI-01** | US-01 | Đăng ký tài khoản học sinh (`student`) và kiểm tra hợp lệ email/mật khẩu | F-01: Accounts and access | WBS 1.6 | Must | 3 | Sprint 1 | Done |
| **PBI-02** | US-02 | Đăng nhập, duy trì phiên (session) và điều hướng theo vai trò | F-01: Accounts and access | WBS 1.6 | Must | 3 | Sprint 1 | Done |
| **PBI-03** | US-03 | Đăng xuất an toàn và bảo vệ CSRF cho các thao tác thay đổi trạng thái | F-01: Accounts and access | WBS 1.6 | Must | 2 | Sprint 1 | Done |
| **PBI-04** | US-04 | Kiểm soát phân quyền vai trò (RBAC) và bảo vệ quyền sở hữu kết quả cá nhân | F-01: Accounts and access | WBS 0.1, 1.8, 2.5 | Must | 5 | Sprint 1 | Done |
| **PBI-05** | US-05 | Duyệt cây danh mục Môn học → Bài học (Subject → Lesson) | F-02: Learning library and PDF reading | WBS 1.7, 3.3 | Must | 3 | Sprint 1 | Done |
| **PBI-06** | US-06 | Tìm kiếm, lọc theo môn/bài học/độ khó và phân trang kho tài liệu học tập | F-02: Learning library and PDF reading | WBS 1.7 | Must | 5 | Sprint 1 | Done |
| **PBI-07** | US-07 | Mở và đọc học liệu PDF bảo mật qua Signed URL tạm thời (chặn nội dung inactive) | F-02: Learning library and PDF reading | WBS 1.7, 1.9 | Must | 5 | Sprint 1 | Done |
| **PBI-08** | US-08 | Tìm kiếm và lọc danh sách đề thi / bài đánh giá sẵn có | F-02: Learning library and PDF reading | WBS 1.7, 2.6 | Must | 2 | Sprint 1 | Done |
| **PBI-09** | US-09 | Quản trị CRUD tài liệu học tập và liên kết lưu trữ cho Teacher/Admin | F-03: Content administration and quality | WBS 1.8 | Must | 5 | Sprint 1 | Done |
| **PBI-10** | US-10 | Quản trị CRUD ngân hàng câu hỏi trắc nghiệm 4 lựa chọn (kèm độ khó 1–10) | F-03: Content administration and quality | WBS 1.8, 2.6 | Must | 5 | Sprint 1 | Done |
| **PBI-11** | US-11 | Quản trị CRUD đề thi, gắn câu hỏi và cấu hình thời lượng làm bài | F-03: Content administration and quality | WBS 1.8, 2.6 | Must | 3 | Sprint 1 | Done |
| **PBI-12** | US-12 | Duy trì tính nhất quán liên kết Bài học – Tài liệu/Câu hỏi cùng môn học | F-03: Content administration and quality | WBS 1.8, 2.2, 3.3 | Should | 3 | Sprint 2 | Done |
| **PBI-13** | US-13 | Bắt đầu lượt thi mới và tiếp tục lượt làm bài đang dở của chính học sinh | F-04: Assessment attempt lifecycle | WBS 2.2, 2.3 | Must | 5 | Sprint 2 | Done |
| **PBI-14** | US-14 | Giao diện làm bài, chuyển câu và tự động lưu đáp án (Autosave) theo thời gian thực | F-04: Assessment attempt lifecycle | WBS 2.1, 2.3, 2.7 | Must | 8 | Sprint 2 | Done |
| **PBI-15** | US-15 | Đồng hồ đếm ngược kiểm soát thời hạn phía server và tự kết thúc khi hết giờ | F-04: Assessment attempt lifecycle | WBS 2.3, 2.4 | Must | 5 | Sprint 2 | Done |
| **PBI-16** | US-16 | Nộp bài và chấm điểm tin cậy hoàn toàn trên server từ đáp án đã lưu | F-04: Assessment attempt lifecycle | WBS 2.4 | Must | 5 | Sprint 2 | Done |
| **PBI-17** | US-17 | Chốt bài duy nhất một lần (Idempotent finalization), chống trùng kết quả & khóa sửa | F-04: Assessment attempt lifecycle | WBS 2.4, 2.7 | Must | 3 | Sprint 2 | Done |
| **PBI-18** | US-18 | Trang kết quả chi tiết: điểm số, đúng/sai, số câu bỏ trống và lời giải từng câu | F-05: Results and personal history | WBS 2.5 | Must | 5 | Sprint 2 | Done |
| **PBI-19** | US-19 | Trang lịch sử làm bài cá nhân (riêng tư theo từng học sinh) | F-05: Results and personal history | WBS 2.5, 2.7 | Should | 5 | Sprint 2 | Done |
| **PBI-20** | US-20 | Gắn tài liệu bổ trợ cho đề thi và hiển thị chủ đề liên quan cho người học | F-07: Supporting content and recommendations | WBS 3.3 | Could | 5 | Sprint 3 | Done |
| **PBI-21** | US-21 | Tính toán và hiển thị năng lực hiện tại (Proficiency) của học sinh theo môn/chủ đề | F-06: Proficiency and adaptive practice | WBS 3.1, 3.2 | Must | 5 | Sprint 3 | Done |
| **PBI-22** | US-22 | Chế độ luyện tập thích ứng: chọn câu hỏi theo năng lực, không lặp & xử lý cạn câu hỏi | F-06: Proficiency and adaptive practice | WBS 3.2 | Must | 13 | Sprint 3 | Done |
| **PBI-23** | US-23 | Phân tích kết quả bài làm và gợi ý tài liệu/bài ôn tập theo `LearningRule` kèm lý do | F-07: Supporting content and recommendations | WBS 3.4 | Should | 8 | Sprint 3 | Done |
| **PBI-24** | US-24 | Bảng điều khiển thống kê học tập & tỷ lệ sai theo câu hỏi/chủ đề cho Admin/Teacher | F-08: Learning analytics | WBS 3.5 | Could | 5 | Sprint 3 | Done |
| **PBI-25** | US-25 | Chuẩn bị, kiểm duyệt dữ liệu mẫu: ngân hàng câu hỏi, đề thi và học liệu khả dụng | F-03: Content administration and quality | WBS 0.4, 2.6 | Should | 3 | Sprint 2 | Done |

---

## 3. Phân bổ theo Epic / Function (`F-01`..`F-08`)

| Epic / Function | Các PBI thuộc Epic | Số lượng PBI | Tổng Story Points |
|---|---|---:|---:|
| **F-01: Accounts and access** | PBI-01, PBI-02, PBI-03, PBI-04 | 4 | 13 SP |
| **F-02: Learning library and PDF reading** | PBI-05, PBI-06, PBI-07, PBI-08 | 4 | 15 SP |
| **F-03: Content administration and quality** | PBI-09, PBI-10, PBI-11, PBI-12, PBI-25 | 5 | 19 SP |
| **F-04: Assessment attempt lifecycle** | PBI-13, PBI-14, PBI-15, PBI-16, PBI-17 | 5 | 26 SP |
| **F-05: Results and personal history** | PBI-18, PBI-19 | 2 | 10 SP |
| **F-06: Proficiency and adaptive practice** | PBI-21, PBI-22 | 2 | 18 SP |
| **F-07: Supporting content and recommendations** | PBI-20, PBI-23 | 2 | 13 SP |
| **F-08: Learning analytics** | PBI-24 | 1 | 5 SP |
| **Tổng cộng** | **PBI-01 .. PBI-25** | **25** | **119 SP** |

---

## 4. Đối soát với kế hoạch WBS (`172880 - Agile_Project_Plan - Nhóm 18.xlsx`)

Trong file Agile Project Plan, tổng điểm từng Sprint gồm cả các tác vụ nền tảng kỹ thuật (Phân tích, UX, Kiến trúc, DB, CI/CD, QA, Tài liệu, Review). Khi chuyển sang Product Backlog định hướng giá trị người dùng, toàn bộ nỗ lực của các tác vụ nền tảng này được phân bổ vào 25 PBI tương ứng của từng Sprint:

| Sprint | WBS trong Agile Project Plan | Tổng SP trong Excel | PBI tương ứng trong Product Backlog | Tổng SP Backlog | Chênh lệch |
|---|---|---:|---|---:|---:|
| **Sprint 1** | WBS `1.1` (3) + `1.2` (5) + `1.3` (3) + `1.4` (3) + `1.5` (3) + `1.6` (5) + `1.7` (8) + `1.8` (8) + `1.9` (3) | **41 SP** | `PBI-01`..`PBI-11` | **41 SP** | 0 |
| **Sprint 2** | WBS `2.1` (3) + `2.2` (5) + `2.3` (8) + `2.4` (8) + `2.5` (8) + `2.6` (3) + `2.7` (5) + `2.8` (2) | **42 SP** | `PBI-12`..`PBI-19`, `PBI-25` | **42 SP** | 0 |
| **Sprint 3** | WBS `3.1` (3) + `3.2` (8) + `3.3` (3) + `3.4` (5) + `3.5` (5) + `3.6` (5) + `3.7` (5) + `3.8` (2) | **36 SP** | `PBI-20`..`PBI-24` | **36 SP** | 0 |
| **Tổng** | **WBS `1.1` → `3.8`** | **119 SP** | **`PBI-01`..`PBI-25`** | **119 SP** | **0** |

*(Lưu ý: Tuần 10 — WBS `0.1`..`0.4` [8 SP] là giai đoạn chuẩn bị trước Sprint 1 và Tuần 16 — WBS `4` [0 SP] là mốc Nghiệm thu & Bảo vệ, không tính vào tổng điểm phát triển 3 Sprint.)*
