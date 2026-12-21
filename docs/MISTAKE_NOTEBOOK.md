# Smart Mistake Notebook & Adaptive Remediation (VISE)

Tài liệu kỹ thuật và hướng dẫn vận hành cho tính năng **Sổ tay lỗi sai thông minh & Ôn tập khắc phục thích ứng** trong `Adaptive_Exam_and_Learn` (VISE).

## 1. Tổng quan nghiệp vụ

- Mỗi sinh viên đăng nhập xem được **Sổ tay lỗi sai** (`/mistakes`) tổng hợp các câu từng trả lời sai trong các lượt làm bài đã hoàn thành (`Attempt.status = 'completed'`, `AttemptAnswer.is_correct IS FALSE`, `AttemptAnswer.selected_option_id IS NOT NULL`).
- Bao gồm bài thi thường, luyện tập thích ứng (`__ADAPTIVE_ENGINE__`) và ôn tập khắc phục (`__REMEDIATION_ENGINE__`). Loại trừ bản nháp (`in_progress`), bỏ dở (`abandoned`), câu chưa chấm và câu bỏ trống.
- Mỗi `(user_id, question_id)` chỉ hiển thị **1 thẻ duy nhất**, đếm riêng tổng lượt sai, giữ chi tiết lần sai mới nhất kể cả khi sau đó học viên trả lời đúng.
- Hai chế độ luyện tập tách biệt:
  - `mistakes_only`: chỉ luyện các câu đã sai thuộc chính học viên (hỗ trợ chọn đích danh, đến hạn, sai nhiều, gần đây, ngẫu nhiên). Không tự thêm câu mới.
  - `adaptive_remediation`: kết hợp **50% `mistake` / 30% `weak_topic` / 20% `challenge`** theo phương pháp phần dư lớn nhất (ưu tiên hòa: `mistake` → `weak_topic` → `challenge`). Các nhóm ứng viên loại trừ nhau hoàn toàn.

## 2. Quy tắc lịch ôn (Spaced Repetition)

- Timestamp lưu theo **UTC**. Ngày ôn xác định theo múi giờ **`Asia/Ho_Chi_Minh`** (mốc `00:00:00` đầu ngày giờ Việt Nam).
- **Trạng thái**:
  - `NEW`: câu vừa trả lời sai và chưa thực hiện ôn lại kể từ lần sai gần nhất (`last_reviewed_at IS NULL` hoặc `last_reviewed_at <= last_wrong_at`).
  - `REVIEWING`: đang ôn tập (đã có lượt ôn sau lần sai hoặc vừa bỏ đánh dấu thủ công) và chưa thành thạo.
  - `MASTERED`: đạt chuỗi đúng ≥ 3 ngày khác nhau (`mastery_source = 'automatic'`) hoặc đánh dấu thủ công (`mastery_source = 'manual'`).
- **Quy tắc cập nhật**:
  - Sai ở bất kỳ phiên hoàn thành nào: xóa mastery (kể cả manual), `correct_streak = 0`, đặt `last_reviewed_at = NULL` (trạng thái quay về `NEW`), hẹn `+1 ngày`, giữ nguyên `note`.
  - Đúng cùng ngày Việt Nam với lần sai gần nhất: chuyển sang `REVIEWING` nhưng không gỡ reset (streak giữ `0`).
  - Ghi chú cá nhân (`note`): câu chưa từng lưu ghi chú có `note_version = 0`; mỗi lần lưu thành công tăng `note_version` lên `1` (`0 → 1 → 2…`). Request `PATCH` bắt buộc có cả `note` và `note_version`; version cũ trả `409 Conflict` và UI giữ nguyên bản nháp.
  - Đúng lặp cùng ngày Việt Nam: không tăng streak, không đẩy xa lịch.
  - Chuỗi đúng các ngày khác nhau: `1 → +3 ngày`, `2 → +7 ngày`, `3 → +14 ngày` (tự động `MASTERED`), `≥4 → +30 ngày`.
  - Đánh dấu thủ công (`manual`): giữ lịch duy trì `+30 ngày` nếu chưa có lịch tương lai, không tạo lượt đúng giả.
  - Bỏ đánh dấu thủ công: đưa về `REVIEWING`, `correct_streak = 0`, đặt `unmastered_at = now` và cho ôn ngay (`next_review_at = now`).

## 3. Phân bổ Quota (Largest Remainder Method)

| Tổng câu | `mistake` (50%) | `weak_topic` (30%) | `challenge` (20%) |
| --- | --- | --- | --- |
| 5 | 3 | 1 | 1 |
| 10 | 5 | 3 | 2 |
| 13 | 6 | 4 | 3 |
| 20 | 10 | 6 | 4 |

Khi thiếu ứng viên ở một nhóm, phần thiếu được phân bổ lại cho các nhóm còn dư theo thứ tự ưu tiên `mistake → weak_topic → challenge`. Nếu tổng vẫn thiếu, `/api/remediation/preview` và `/api/remediation/start` báo rõ số câu rút ngắn để người dùng xác nhận.

## 4. ERD (Phần bổ sung)

```mermaid
erDiagram
    users ||--o{ mistake_progress : has
    questions ||--o{ mistake_progress : tracked_in
    attempts ||--o| remediation_sessions : backs
    users ||--o{ remediation_sessions : owns
    subjects ||--o{ remediation_sessions : scopes
    questions ||--o{ remediation_sessions : current_question

    attempts {
        int id PK
        int user_id FK
        int assessment_id FK
        string status
        timestamptz submit_time
        timestamptz progress_processed_at
    }
    mistake_progress {
        int user_id PK,FK
        int question_id PK,FK
        text note
        int note_version
        timestamptz note_updated_at
        int correct_streak
        timestamptz last_reviewed_at
        timestamptz last_counted_correct_at
        timestamptz last_wrong_at
        int last_processed_attempt_id
        timestamptz next_review_at
        timestamptz mastered_at
        string mastery_source
        timestamptz unmastered_at
        int version
    }
    remediation_sessions {
        int id PK
        int attempt_id UK,FK
        int user_id FK
        int subject_id FK
        string mode
        string idempotency_key
        string request_payload_hash
        jsonb config_json
        int requested_count
        int actual_count
        jsonb quota_json
        float initial_level
        float current_level
        int current_question_id FK
        int current_order
        jsonb allocated_items_json
        jsonb results_json
        string completion_reason
        timestamptz processed_at
    }
```

## 5. Component Diagram

```mermaid
flowchart LR
    UI["Templates + Vanilla JS\n(mistakes.html, remediation.html)"]
    BP["Blueprint app/notebook/\n(routes.py)"]
    Q["queries.py\n(PostgreSQL Aggregation + unaccent)"]
    RS["review_service.py\n(Spaced Repetition + Lock FOR UPDATE)"]
    REM["remediation.py\n(Quota + Snapshot + Idempotency)"]
    CLI["commands.py\n(flask backfill-mistakes)"]
    LIB["app/library/routes.py\n(Quiz / Adaptive finalize hooks)"]
    ADM["app/admin/read_routes.py\n(Cô lập thống kê KPI)"]
    DB[("PostgreSQL")]

    UI --> BP
    BP --> Q
    BP --> RS
    BP --> REM
    LIB --> RS
    ADM -.exclude REMEDIATION_MARKER.-> DB
    CLI --> RS
    Q --> DB
    RS --> DB
    REM --> RS
    REM --> DB
```

## 6. Sequence Diagrams

### Xem lại lỗi sai & cập nhật ghi chú

```mermaid
sequenceDiagram
    actor SV as Sinh viên
    participant UI as mistakes.js
    participant API as app/notebook/routes.py
    participant DB as PostgreSQL

    SV->>UI: Mở /mistakes
    UI->>API: GET /api/mistakes/filters, /summary, /mistakes
    API->>DB: Truy vấn LEFT JOIN mistake_progress (read-only)
    DB-->>API: Dữ liệu tổng hợp & phân trang
    API-->>UI: KPI + danh sách câu sai
    SV->>UI: Mở chi tiết & Lưu ghi chú
    UI->>API: PATCH /api/mistakes/<qid>/note (note, note_version + CSRF)
    API->>DB: Kiểm tra note_version FOR UPDATE
    alt Xung đột phiên bản
        API-->>UI: 409 Conflict (giữ nguyên bản nháp trên UI)
    else Hợp lệ
        API-->>UI: 200 OK (note_version mới)
    end
```

### Luyện tập khắc phục (Adaptive Remediation)

```mermaid
sequenceDiagram
    actor SV as Sinh viên
    participant UI as mistakes.js / remediation.js
    participant API as app/notebook/routes.py
    participant REM as remediation.py
    participant RS as review_service.py
    participant DB as PostgreSQL

    SV->>UI: Mở modal ôn tập & xác nhận
    UI->>API: POST /api/remediation/preview
    API->>REM: Tính pool loại trừ nhau & quota
    API-->>UI: Số khả dụng, phân bổ, cảnh báo
    UI->>API: POST /api/remediation/start (Idempotency-Key)
    API->>REM: Tạo Attempt + RemediationSession + snapshot câu
    API-->>UI: 201 Created (session_url, chỉ trả câu 1, ẩn đáp án)
    loop Mỗi câu
        SV->>UI: Chọn đáp án & Kiểm tra
        UI->>API: POST /api/remediation/<id>/answer
        API->>REM: Chấm theo snapshot, cập nhật level, cấp câu kế
        API-->>UI: Phản hồi đúng/sai, giải thích, câu kế hoặc results
    end
    REM->>RS: apply_attempt_progress (khi completed, khóa FOR UPDATE)
    RS->>DB: Cập nhật mistake_progress & set progress_processed_at
```

## 7. Danh sách API chính

| Method | Endpoint | Mô tả |
| --- | --- | --- |
| `GET` | `/mistakes` | Trang chính Sổ tay lỗi sai |
| `GET` | `/remediation/<id>` | Trang làm phiên ôn tập (hỗ trợ reload/resume) |
| `GET` | `/remediation/<id>/results` | Trang kết quả phiên ôn tập |
| `GET` | `/api/mistakes/filters` | Môn học và bài học có câu sai |
| `GET` | `/api/mistakes/summary` | KPI, tiến độ, phân bố theo bài học |
| `GET` | `/api/mistakes` | Danh sách phân trang, lọc, tìm kiếm không dấu, sort |
| `GET` | `/api/mistakes/<qid>` | Chi tiết câu hỏi, phương án, giải thích, lịch sử |
| `PATCH` | `/api/mistakes/<qid>/note` | Lưu/sửa/xóa ghi chú (`note_version` chống ghi đè) |
| `PATCH` | `/api/mistakes/<qid>/mastery` | Đặt/bỏ thành thạo (`mastered: bool`) |
| `POST` | `/api/remediation/preview` | Xem trước ứng viên, quota, cảnh báo |
| `POST` | `/api/remediation/start` | Tạo/trả lại phiên theo `Idempotency-Key` |
| `GET` | `/api/remediation/<id>` | Khôi phục trạng thái phiên (không lộ đáp án câu chưa làm) |
| `POST` | `/api/remediation/<id>/answer` | Nộp câu hiện tại (chống đổi đáp án → 409) |
| `POST` | `/api/remediation/<id>/finish` | Kết thúc sớm hoặc bỏ dở |
| `GET` | `/api/remediation/<id>/results` | Kết quả cố định sau hoàn thành |

## 8. Migration, Backfill và Vận hành Local (PowerShell)

Revision Alembic:
- **`20261220_01`** (nối từ `20261116_01`): thêm bảng `mistake_progress`, `remediation_sessions` và cột `attempts.progress_processed_at`. Downgrade có guard từ chối khi còn `remediation_sessions` để tránh để lại `Attempt` mồ côi.
- **`20261221_01`** (nối từ `20261220_01`): cho phép `note_version >= 0` (mặc định `0`), gộp an toàn container trùng nếu có (giữ nguyên toàn bộ `Attempt`) và tạo partial unique index `uq_assessments_remediation_subject` trên `assessments(subject_id) WHERE description = '__REMEDIATION_ENGINE__'`.
- **`20261221_02`** (nối từ `20261221_01`) chuẩn hóa các dòng cũ có `note_version = 1`, `note IS NULL` và `note_updated_at IS NULL` về phiên bản 0. Mọi thao tác lưu hoặc xóa ghi chú đều ghi thời điểm cập nhật. Migration giữ nguyên các dòng có dấu vết chỉnh sửa và mọi trường tiến độ. Hạ về `20261221_01` vẫn giữ phiên bản 0 vì schema này đã hỗ trợ giá trị đó.

SQLAlchemy và PostgreSQL cùng khai báo chỉ mục unique có điều kiện cho mỗi môn. Sau khi nâng cấp, chạy `flask db check` để phát hiện chênh lệch giữa schema và model.

Backfill chỉ xử lý dòng còn thiếu hoặc có tiến độ cũ hơn lịch sử đã hoàn thành. Hai chế độ so sánh thời điểm làm bài và dùng ID lượt làm để phân định khi trùng thời điểm. Cả hai đều giữ nguyên đánh dấu thủ công và thao tác bỏ đánh dấu. Với dữ liệu ổn định, `would_update` bằng `updated` và lần áp dụng tiếp theo trả 0. Khi có giao dịch đồng thời, chế độ ghi kiểm tra lại dòng sau khi lấy khóa `FOR UPDATE`, nên số dòng thực tế có thể thấp hơn dự báo.

```powershell
# Từ thư mục Adaptive_Exam_and_Learn
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Migration (chỉ chạy trên DB PostgreSQL local cô lập đã xác minh an toàn)
flask db upgrade
flask db check

# Backfill dữ liệu cũ: luôn chạy dry-run trước
flask backfill-mistakes --dry-run --batch-size 100

# Ghi thật sau khi đã kiểm tra số lượng dry-run
flask backfill-mistakes --apply --batch-size 100

# Chạy ứng dụng local
python run.py

# Chạy test (chỉ khi TEST_DATABASE_URL trỏ exam_test riêng, khác DATABASE_URL)
$env:ALLOW_TEST_DB_RESET = "yes"
pytest
```

**Rollback cảnh báo:** `flask db downgrade 20261116_01` sẽ bị **từ chối** nếu trong bảng `remediation_sessions` còn dữ liệu (bảo vệ không để lại `Attempt` mồ côi). Cần xuất/dọn dẹp dữ liệu Remediation có chủ đích trước khi rollback hoàn toàn. Không chạy downgrade trên DB có dữ liệu cần giữ.

## 9. Kịch bản Demo 3–5 phút

1. Đăng nhập tài khoản sinh viên → làm 1 bài thi có câu đúng, sai và bỏ trống → nộp bài.
2. Từ trang kết quả, nhấn **Mở câu sai trong Sổ tay** (`/mistakes?attempt_id=...`).
3. Xem 4 thẻ KPI, progress bar và biểu đồ lỗi theo bài học; thử tìm kiếm tiếng Việt không dấu (vd: `tang giao van`).
4. Mở chi tiết 1 câu → xem đáp án sai gần nhất (đỏ) vs đáp án đúng (xanh) → nhập ghi chú cá nhân → Lưu → tải lại trang để xác minh bền vững.
5. Thử Đánh dấu thành thạo / Bỏ đánh dấu → quan sát KPI và progress bar đồng bộ tức thì.
6. Chọn nhiều câu sai → mở modal **Luyện câu đã chọn** → kiểm tra Preview → bắt đầu phiên `mistakes_only` → refresh giữa chừng để xác minh resume → hoàn tất và xem trang kết quả.
7. Mở **Ôn tập hôm nay** (`adaptive_remediation`) → xem phân bổ 50/30/20 → hoàn thành phiên → xác nhận điểm thi/KPI ở trang Lịch sử và Admin Dashboard không bị ảnh hưởng.

## 10. Giới hạn hiện tại

- Dữ liệu lịch sử trước khi triển khai không có snapshot nên hiển thị nội dung/phương án theo phiên bản câu hỏi hiện tại (có thông báo rõ trên UI).
- Các phiên mới của `remediation_sessions` lưu snapshot tối thiểu phục vụ chấm đúng theo đề đã cấp và không bao giờ trả snapshot thô qua API.

## 11. Kết quả QA Round 3 ngày 21/12/2026

- Toàn bộ 127 ca pytest đều qua, gồm 123 ca trước đó và 4 ca hồi quy mới về chỉ mục, migration dữ liệu và backfill. Không có ca bị bỏ qua.
- DB trống và DB có dữ liệu ở `20261220_01` đều nâng cấp thành công lên `20261221_02`. `flask db check` trả mã 0 trên cả hai. Khi còn hai phiên ôn tập, guard chặn hạ từ `20261220_01` về `20261116_01` và giữ nguyên cả hai phiên.
- PostgreSQL 16.6 trên DB cô lập. Khi hai giao dịch cùng lưu ghi chú phiên bản 0, một giao dịch nhận HTTP 200 với phiên bản 1, giao dịch còn lại nhận 409. Năm yêu cầu tạo phiên đồng thời với các khóa khác nhau tạo năm phiên dùng chung một đề nội bộ.
- Backfill chờ khóa và giữ nguyên tiến độ mới hơn, ghi chú, đánh dấu và bỏ đánh dấu thủ công. Trên bốn cặp người dùng và câu hỏi, dry-run dự báo một dòng, apply ghi một dòng và lần chạy lại ghi 0 dòng.
- Chrome headless đã chạy 42 lượt kiểm tra giao diện ở các chiều rộng 320, 375, 390, 768, 1280 và 1440 px khi chặn CDN. Khi bật CDN, Chart.js 4.6.3 vẽ biểu đồ và MathJax 3.2.2 hiển thị công thức mẫu ở cả sáu chiều rộng.
