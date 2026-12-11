# Biểu đồ Tuần tự UML (Sequence Diagram) — Hệ thống VISE (Adaptive Exam & Learn)

- **Dự án:** VISE — Adaptive Exam and Learn (Nhóm 18 — IT3180)
- **Hạng mục bàn giao:** Mục **6 — UML Diagrams → Sequence Diagram** (dòng 11 trong `docs/172880_SE_18_Checklist_Template.xlsx`)
- **Phạm vi bao phủ:** **8 sơ đồ Sequence Diagram chuẩn UML 2.5 (`SD-01` .. `SD-08`)**, mỗi sơ đồ cô đọng trong **4–5 Lifelines kiến trúc BCE** (`<<boundary>>`, `<<control>>`, `<<entity>>`, `<<system>>`) với từng cặp **Request – Response đơn hướng tường minh** (không viết gộp hai hành động trên một mũi tên, thanh Activation đóng/mở đúng phạm vi từng nhánh `alt`/`opt`/`loop`), bao phủ trọn vẹn **8 phân hệ (`F-01` .. `F-08`)**, **22 Use Case (`UC-01` .. `UC-22`)**, **14 quy tắc nghiệp vụ (`BR-01` .. `BR-14`)** và **WBS `0.4` – `3.5`** theo đúng mã nguồn Flask/SQLAlchemy/Supabase thực tế.
- **Tài liệu đối chiếu:**
  - Đặc tả bài toán & Quy tắc nghiệp vụ: [`docs/requirements/01_BUSINESS_PROBLEM.md`](../requirements/01_BUSINESS_PROBLEM.md)
  - Kế hoạch WBS 3 Sprint: [`docs/172880 - Agile_Project_Plan - Nhóm 18.xlsx`](../172880%20-%20Agile_Project_Plan%20-%20Nh%C3%B3m%2018.xlsx)
  - Biểu đồ Use Case UML: [`docs/diagrams/use-case-diagram.md`](use-case-diagram.md) (`uc1.drawio`, `uc2.drawio`, `uc3.drawio`)
- **Danh sách tệp bản vẽ bàn giao (`.drawio` chỉnh sửa được & ảnh `.png` sắc nét 2x):**
  - **Workbook tổng hợp đủ 8 tab (`SD-01` .. `SD-08`):** [`sequence-diagrams.drawio`](sequence-diagrams.drawio)
  1. [`sd1.drawio`](sd1.drawio) · [`sd1.png`](sd1.png) — Đăng ký, Đăng nhập, Quản lý Phiên & Bảo vệ CSRF/RBAC (`F-01`)
  2. [`sd2.drawio`](sd2.drawio) · [`sd2.png`](sd2.png) — Tra cứu Kho Học liệu & Đọc PDF Bảo mật qua Signed URL (`F-02`, `F-07`)
  3. [`sd3.drawio`](sd3.drawio) · [`sd3.png`](sd3.png) — Bắt đầu / Tiếp tục Làm bài thi & Tự động Lưu đáp án (`F-04`)
  4. [`sd4.drawio`](sd4.drawio) · [`sd4.png`](sd4.png) — Giám sát Thời hạn, Tự động Đóng phiên & Chấm điểm Server (`F-04`)
  5. [`sd5.drawio`](sd5.drawio) · [`sd5.png`](sd5.png) — Kết quả Chi tiết, Lịch sử Cá nhân & Gợi ý Ôn tập `LearningRule` (`F-05`, `F-07`)
  6. [`sd6.drawio`](sd6.drawio) · [`sd6.png`](sd6.png) — Ước lượng Trình độ (1–10) & Luyện tập Thích ứng (`F-06`)
  7. [`sd7.drawio`](sd7.drawio) · [`sd7.png`](sd7.png) — Quản trị Nội dung, Câu hỏi, Đề thi, `LearningRule` & Import CLI (`F-03`, `F-07`)
  8. [`sd8.drawio`](sd8.drawio) · [`sd8.png`](sd8.png) — Phân quyền Vai trò Người dùng (Admin RBAC) & Thống kê Học tập (`F-01`, `F-08`)

---

## 1. Kiến trúc Phân tầng & Danh mục Lifelines

| Phân tầng UML | Stereotype | Thành phần trong VISE | Tệp mã nguồn thực tế |
|---|---|---|---|
| **Tác nhân** | `<<actor>>` | **Khách**, **Học viên (`student`)**, **Giảng viên (`teacher`)**, **Quản trị viên (`admin`)** | Phân quyền trên cột `users.role` |
| **Giao diện Client** | `<<boundary>>` | Jinja2 Templates + Vanilla JS (`auth.js`, `account.js`, `quiz.js`, `practice.js`, `admin.js`) + `localStorage` | `templates/*.html`, `js/*.js` |
| **Chốt chặn Bảo mật** | `<<control>>` | `CSRFProtect` (`X-CSRF-Token`), `@login_required`, `@role_required`, `@staff_required`, `@private_response` | `app/common/csrf.py`, `app/common/decorators.py`, `app/common/read_access.py` |
| **Tầng Điều phối** | `<<control>>` | `auth_bp`, `subjects_bp`, `library_bp`, `admin_bp`, `admin_read_bp`, Flask CLI (`seed`, `import-db`) | `app/auth/`, `app/subject_routes.py`, `app/library/`, `app/admin/`, `app/seed/` |
| **Dịch vụ & Thuật toán** | `<<control>>` | Chấm điểm (`_grade_and_finalize_attempt`), Thích ứng & Gợi ý (`adaptive.py`), Kho PDF (`material_storage.py`) | `app/common/adaptive.py`, `app/common/material_storage.py`, `app/common/difficulty.py` |
| **Dữ liệu & Hệ thống ngoài** | `<<entity>>` / `<<system>>` | **PostgreSQL** (13 SQLAlchemy Models) + **Flask Signed Session** + **Supabase Storage API** (`/object/sign`) | `app/models/schema.py`, `app/models/hierarchy.py` |

---

## 2. SD-01 — Đăng ký, Đăng nhập, Quản lý Phiên & Bảo vệ CSRF/RBAC

- **File nguồn & Ảnh:** [`docs/diagrams/sd1.drawio`](sd1.drawio) · [`docs/diagrams/sd1.png`](sd1.png)
- **Phạm vi:** `F-01` · `UC-01`, `UC-02`, `UC-03` · `BR-01` (kiểm tra khớp mật khẩu tại client, đăng ký cố định `role='student'`), `BR-02` (xác thực CSRF, kiểm tra mật khẩu có điều kiện `user != None` & đọc lại `User` từ DB ở `/api/auth/me`) · WBS `1.6`

![Biểu đồ Tuần tự SD-01: Đăng ký, Đăng nhập, Quản lý Phiên & Bảo vệ CSRF/RBAC](sd1.png)

<details>
<summary><b>Xem mã nguồn Mermaid <code>sequenceDiagram</code> (SD-01 — 29 bước)</b></summary>

```mermaid
sequenceDiagram
    autonumber
    actor User as Khách / Người dùng
    participant FE as Trình duyệt (auth.js)
    participant Guard as CSRF & Auth Guard (csrf.py, decorators.py)
    participant AuthBP as Auth Blueprint (app/auth/routes.py)
    participant DB as PostgreSQL DB (users)

    User->>FE: Mở trang /register hoặc /login
    FE->>AuthBP: GET /register hoặc GET /login
    AuthBP-->>FE: 200 OK HTML (kèm meta csrf-token từ expose_csrf_token)

    opt Đăng ký tài khoản học viên mới (UC-01, BR-01)
        User->>FE: Nhập email, họ tên, SĐT, study_type, mật khẩu & xác nhận
        FE->>FE: Kiểm tra khớp mật khẩu (lệch -> báo 'Hai mật khẩu chưa khớp.')
        FE->>Guard: POST /api/auth/register (X-CSRF-Token, email, password, full_name, study_type)
        Guard->>AuthBP: Xác thực CSRF hợp lệ -> register() (kiểm tra email, mật khẩu >= 6 ký tự)
        AuthBP->>DB: SELECT users WHERE email = :email
        DB-->>AuthBP: existing_user | None
        alt CSRF / dữ liệu không hợp lệ (400) hoặc Email đã tồn tại (409)
            AuthBP-->>FE: 400 Bad Request / 409 Conflict ('Email đã được sử dụng.')
        else Hợp lệ & chưa tồn tại -> Cố định role='student' & băm mật khẩu (BR-01)
            AuthBP->>DB: INSERT User(role='student', set_password()) + commit()
            DB-->>AuthBP: Committed user_id
            AuthBP-->>FE: 201 Created ('Đăng ký thành công.') -> chuyển sang /login
        end
    end

    User->>FE: Nhập email & mật khẩu đăng nhập (UC-02)
    FE->>Guard: POST /api/auth/login (X-CSRF-Token, email, password)
    Guard->>AuthBP: Xác thực CSRF hợp lệ -> login()
    AuthBP->>DB: SELECT users WHERE email = :email
    DB-->>AuthBP: user | None (chỉ gọi check_password khi user != None)
    alt Không tìm thấy email hoặc mật khẩu không khớp
        AuthBP-->>FE: 401 Unauthorized ('Email hoặc mật khẩu không đúng.')
    else Xác thực thành công -> Thiết lập phiên & điều hướng theo vai trò (UC-03)
        AuthBP->>AuthBP: session.clear(), login_user(user), chọn redirect_url (/admin | /account)
        AuthBP-->>FE: 200 OK (user, redirect_url) + Set-Cookie session
    end

    opt Kiểm tra phiên làm việc hiện hành (UC-03, BR-02)
        FE->>Guard: GET /api/auth/me (@login_required)
        Guard->>DB: get_current_user() -> SELECT users WHERE id = :session_user_id (BR-02)
        DB-->>Guard: current_user
        Guard-->>FE: 200 OK (_user_data)
    end

    opt Đăng xuất khỏi hệ thống từ trang /account hoặc /admin (UC-02)
        User->>FE: Bấm 'Đăng xuất' trên thanh điều hướng (/account hoặc /admin)
        FE->>Guard: POST /api/auth/logout (X-CSRF-Token)
        Guard->>AuthBP: Xác thực CSRF -> logout() (logout_user(), session.clear())
        AuthBP-->>FE: 200 OK ('Đăng xuất thành công.') -> chuyển về /login
    end
```

</details>

---

## 3. SD-02 — Tra cứu Kho Học liệu & Đọc PDF Bảo mật qua Signed URL

- **File nguồn & Ảnh:** [`docs/diagrams/sd2.drawio`](sd2.drawio) · [`docs/diagrams/sd2.png`](sd2.png)
- **Phạm vi:** `F-02`, `F-07` · `UC-04`, `UC-05`, `UC-05a`, `UC-06`, `UC-20a` · `BR-10` (tách bạch luồng tải trang đọc `<iframe src="/api/materials/{id}/file">` với cấp Signed URL 3600s từ Supabase hoặc chuẩn hóa `legacy_pdf_url` nội bộ), `BR-11` (chặn tài liệu/môn học `is_active=False` ở cả 2 bước `/reading` và `/file`) · WBS `1.7`, `1.9`, `3.3`

![Biểu đồ Tuần tự SD-02: Tra cứu Kho Học liệu & Đọc PDF Bảo mật qua Signed URL](sd2.png)

<details>
<summary><b>Xem mã nguồn Mermaid <code>sequenceDiagram</code> (SD-02 — 26 bước)</b></summary>

```mermaid
sequenceDiagram
    autonumber
    actor Learner as Khách / Học viên
    participant FE as Trình duyệt (account.js, material_reader.html)
    participant LibBP as Subjects & Library BP (@login_required, @private_response)
    participant DB as PostgreSQL DB (Subject, Lesson, Material, Assessment)
    participant Supabase as Supabase Storage (material_storage.py)

    Learner->>FE: Mở không gian học tập (/account) (UC-04)
    FE->>LibBP: GET /api/subjects & GET /api/lessons (nạp bộ lọc Môn -> Bài học)
    LibBP->>DB: SELECT Subject active & Lesson status='published'
    DB-->>LibBP: Danh sách môn học & bài học theo thứ tự
    LibBP-->>FE: 200 OK danh mục Môn học & Bài học

    Learner->>FE: Chọn tab (Tài liệu / Đề ôn tập), lọc môn/bài học/độ khó hoặc nhập từ khóa (UC-04, UC-06)
    FE->>LibBP: GET /api/materials hoặc GET /api/assessments (?search&subject_id&lesson_id&page)
    LibBP->>DB: SELECT nội dung active (tìm không dấu unaccent, bỏ đề ẩn, phân trang)
    DB-->>LibBP: Danh sách học liệu (file_endpoint) hoặc đề thi (ẩn đáp án, kèm liên kết)
    LibBP-->>FE: 200 OK JSON + pagination (kèm tài liệu bổ trợ & chủ đề liên quan UC-20a)

    Learner->>FE: Bấm 'Mở tài liệu' (/reading?id={material_id}) (UC-05)
    FE->>LibBP: GET /reading?id={material_id} (@login_required)
    LibBP->>DB: SELECT Material & Subject (kiểm tra Material.is_active & Subject.is_active - BR-11)
    DB-->>LibBP: material | None
    alt Chưa đăng nhập (302 /login) hoặc Tài liệu / Môn học bị ẩn (404) (BR-11)
        LibBP-->>FE: 302 Redirect /login | hoặc 404 Not Found ('Không tìm thấy tài liệu.')
    else Đã đăng nhập & nội dung hợp lệ -> Tải khung đọc và cấp URL PDF (UC-05a, BR-10)
        LibBP-->>FE: 200 OK material_reader.html (nhúng <iframe src='/api/materials/{id}/file'>)
        FE->>LibBP: GET /api/materials/{id}/file (@login_required, @private_response)
        LibBP->>DB: Xác minh lại Material.is_active & Subject.is_active (BR-11)
        DB-->>LibBP: material hợp lệ (storage_path hoặc file_url)
        alt Tài liệu lưu trên Supabase Storage (storage_path) (UC-05a, BR-10)
            LibBP->>Supabase: create_pdf_url() -> POST /object/sign/materials/{path} (expiresIn=3600, NoRedirect)
            Supabase-->>LibBP: 200 OK signedURL ngắn hạn
            LibBP-->>FE: 302 Redirect tới Signed URL (Cache-Control: private, no-store, no-referrer)
            FE->>Supabase: GET luồng PDF trực tiếp qua Signed URL tạm thời
            Supabase-->>FE: 200 OK application/pdf -> Hiển thị PDF trong trình đọc
        else Tài liệu đường dẫn tĩnh nội bộ hoặc URL ngoài (file_url) (BR-10)
            LibBP->>LibBP: legacy_pdf_url(file_url) chuẩn hóa đường dẫn /static/pdf/... an toàn
            LibBP-->>FE: 302 Redirect tới URL PDF tĩnh (Cache-Control: private, no-store)
        end
    end
```

</details>

---

## 4. SD-03 — Bắt đầu / Tiếp tục Làm bài thi & Tự động Lưu đáp án (Autosave)

- **File nguồn & Ảnh:** [`docs/diagrams/sd3.drawio`](sd3.drawio) · [`docs/diagrams/sd3.png`](sd3.png)
- **Phạm vi:** `F-04` · `UC-12`, `UC-13` · `BR-03` (chỉ thao tác trên `Attempt` của chính mình), `BR-08` (tải lại trang giữ nguyên `start_time` gốc; tham số `retake=1` chuyển phiên cũ sang `abandoned` để tạo phiên mới; tự động đồng bộ lại hàng đợi `dirtyAnswers` khi mạng phục hồi) · WBS `2.1`, `2.2`, `2.3`

![Biểu đồ Tuần tự SD-03: Bắt đầu / Tiếp tục Làm bài thi & Tự động Lưu đáp án](sd3.png)

<details>
<summary><b>Xem mã nguồn Mermaid <code>sequenceDiagram</code> (SD-03 — 21 bước)</b></summary>

```mermaid
sequenceDiagram
    autonumber
    actor Student as Học viên (Student)
    participant QuizUI as Trình duyệt & quiz.js (Timer + localStorage)
    participant LibBP as Library Blueprint (CSRF, @login_required)
    participant DB as PostgreSQL DB (Assessment, Attempt, Answer)

    Student->>QuizUI: Bấm 'Làm bài' hoặc 'Làm lại' (/quiz?id={id} hoặc &retake=1) (UC-12)
    QuizUI->>LibBP: GET /quiz?id={assessment_id} (kèm retake=1 nếu làm lại)
    LibBP->>DB: SELECT Assessment active + tìm Attempt(user_id, status='in_progress')
    DB-->>LibBP: assessment, câu hỏi active & attempt hiện có (hoặc None)
    alt Có phiên in_progress cũ đã hết giờ VÀ không có tham số retake=1
        LibBP->>DB: _grade_and_finalize_attempt(now=deadline) -> chấm & chốt completed
        DB-->>LibBP: finalized_attempt
        LibBP-->>QuizUI: 302 Redirect /quiz/results?attempt_id={id}&auto_submitted=1
    else Tiếp tục phiên còn hạn (BR-08), Làm lại (retake=1), hoặc Tạo phiên mới
        LibBP->>DB: Đổi phiên cũ sang abandoned (nếu retake=1); nạp saved_answers hoặc INSERT Attempt
        DB-->>LibBP: attempt hiện hành, saved_answers & tài liệu bổ trợ
        LibBP-->>QuizUI: 200 OK quiz.html (attemptId, savedAnswers, remainingSeconds)
        QuizUI->>QuizUI: Khôi phục đáp án tạm từ localStorage & bắt đầu đếm ngược
        loop Mỗi khi chọn / xóa đáp án hoặc mạng phục hồi gửi lô dirtyAnswers (UC-13)
            Student->>QuizUI: Chọn hoặc xóa đáp án -> sao lưu ngay localStorage['vise_attempt_{id}']
            QuizUI->>LibBP: POST /api/attempts/{id}/answers (X-CSRF-Token, question_id | answers[])
            LibBP->>DB: SELECT Attempt & Assessment (kiểm tra attempt.user_id == uid BR-03 & deadline)
            DB-->>LibBP: attempt, assessment & thời hạn còn lại
            alt Không thuộc học viên (404), bài đã nộp (409), hoặc vừa quá hạn Server (BR-08)
                LibBP->>DB: Nếu now >= deadline -> _grade_and_finalize_attempt(now=deadline)
                DB-->>LibBP: Trạng thái chốt phiên (nếu hết giờ)
                LibBP-->>QuizUI: 404 / 409 | hoặc trả 200 {expired: true, redirect_url}
            else Còn thời hạn & phương án hợp lệ thuộc câu hỏi của đề thi
                LibBP->>DB: Upsert AttemptAnswer (selected_option_id, is_correct=None) + commit()
                DB-->>LibBP: saved_count
                LibBP-->>QuizUI: 200 OK (saved=true, saved_count, remaining_seconds) -> báo 'Đã lưu'
            end
        end
    end
```

</details>

---

## 5. SD-04 — Giám sát Thời hạn, Tự động Đóng phiên & Chấm điểm Phía Server

- **File nguồn & Ảnh:** [`docs/diagrams/sd4.drawio`](sd4.drawio) · [`docs/diagrams/sd4.png`](sd4.png)
- **Phạm vi:** `F-04` · `UC-14`, `UC-15` · `BR-03` (xác minh chủ bài thi), `BR-07` (chấm điểm trên server từ `QuestionOption.is_correct` & `aq.points`), `BR-08` (chốt điểm idempotent đúng 1 lần, bỏ qua đáp án gửi muộn sau `deadline`, hỗ trợ cơ chế dự phòng HTML Form `POST /quiz`) · WBS `2.3`, `2.4`

![Biểu đồ Tuần tự SD-04: Giám sát Thời hạn, Tự động Đóng phiên & Chấm điểm Phía Server](sd4.png)

<details>
<summary><b>Xem mã nguồn Mermaid <code>sequenceDiagram</code> (SD-04 — 27 bước)</b></summary>

```mermaid
sequenceDiagram
    autonumber
    actor Student as Học viên (Student)
    participant QuizUI as Trình duyệt (quiz.js)
    participant LibBP as Library Blueprint (submit_attempt)
    participant Grader as Server Grader (_grade_and_finalize_attempt)
    participant DB as PostgreSQL DB (Assessment, Attempt, Answer, Option)

    Student->>QuizUI: Xác nhận hộp thoại 'Nộp bài' (UC-15) (hoặc đồng hồ về 00:00 tự nộp UC-14)
    QuizUI->>LibBP: POST /api/attempts/{id}/submit (X-CSRF-Token, answers, auto_submitted)
    LibBP->>DB: SELECT Attempt & Assessment (kiểm tra attempt.user_id == uid - BR-03)
    DB-->>LibBP: attempt & assessment (hoặc None)

    alt Không tồn tại hoặc không thuộc học viên (BR-03)
        LibBP-->>QuizUI: 404 Not Found ('Không tìm thấy phiên làm bài.')
    else Attempt đã completed trước đó (Idempotent - không chấm trùng) (BR-08)
        LibBP-->>QuizUI: 200 OK trả ngay kết quả đã lưu (score, is_passed, redirect_url)
    else Attempt đang in_progress -> Chấm điểm một lần duy nhất trên Server (BR-07, BR-08)
        LibBP->>Grader: _grade_and_finalize_attempt() (bỏ qua answers gửi muộn nếu utcnow() > deadline)
        Grader->>DB: SELECT AttemptAnswer đã lưu + AssessmentQuestion active kèm Question.options
        DB-->>Grader: Dữ liệu bài làm, đáp án đúng (opt.is_correct) & thang điểm (aq.points)
        Grader->>Grader: Điền câu bỏ trống, chấm is_correct & tính điểm theo aq.points (BR-07)
        Grader->>DB: UPDATE Attempt SET score, correct_answers, status='completed', submit_time + commit()
        DB-->>Grader: Committed
        Grader-->>LibBP: finalized_attempt
        LibBP-->>QuizUI: 200 OK (score, correct_answers, is_passed, redirect_url)
        QuizUI-->>Student: Xóa localStorage['vise_attempt_{id}'] & chuyển sang trang Kết quả
    end

    opt Dự phòng khi gọi Fetch API gặp lỗi mạng (HTML Form Fallback) (UC-15)
        QuizUI->>LibBP: POST /quiz?id={assessment_id} (form.submit() dự phòng kèm csrf_token)
        LibBP->>Grader: Kiểm tra deadline & gọi _grade_and_finalize_attempt()
        Grader->>DB: Đối chiếu đáp án, UPDATE Attempt(status='completed', score) + commit()
        DB-->>Grader: Committed
        Grader-->>LibBP: finalized_attempt
        LibBP-->>QuizUI: 302 Redirect /quiz/results?attempt_id={id}
    end

    opt Tự động chốt các phiên bỏ dở quá hạn khi mở Lịch sử / Thống kê (UC-14)
        QuizUI->>LibBP: GET /api/attempts* (Lịch sử) hoặc GET /api/admin/overview|analytics
        LibBP->>Grader: _finalize_expired_user_attempts() / finalize_all_expired_attempts()
        Grader->>DB: Quét mọi Attempt in_progress có now >= deadline -> chấm điểm & chốt completed
        DB-->>Grader: Danh sách phiên quá hạn đã chốt
        Grader-->>LibBP: Hoàn tất đồng bộ trạng thái quá hạn
        LibBP-->>QuizUI: 200 OK JSON lịch sử / thống kê đã cập nhật
    end
```

</details>

---

## 6. SD-05 — Kết quả Chi tiết, Lịch sử Cá nhân & Gợi ý Ôn tập `LearningRule`

- **File nguồn & Ảnh:** [`docs/diagrams/sd5.drawio`](sd5.drawio) · [`docs/diagrams/sd5.png`](sd5.png)
- **Phạm vi:** `F-05`, `F-07` · `UC-16`, `UC-17`, `UC-20b`, `UC-21` · `BR-03` (riêng tư theo học viên, Staff xem được khi rà soát; điều hướng quay lại `/quiz` nếu chủ bài mở phiên đang làm dở còn giờ), `BR-09` & `BR-12` (bảo toàn lịch sử câu hỏi `is_retired`), `BR-14` (nêu rõ lý do gợi ý `reason` và xử lý `no_review_needed`) · WBS `2.5`, `3.4`

![Biểu đồ Tuần tự SD-05: Kết quả Chi tiết, Lịch sử Cá nhân & Gợi ý Ôn tập LearningRule](sd5.png)

<details>
<summary><b>Xem mã nguồn Mermaid <code>sequenceDiagram</code> (SD-05 — 19 bước)</b></summary>

```mermaid
sequenceDiagram
    autonumber
    actor Viewer as Học viên / Giảng viên
    participant FE as Trình duyệt (results.html, history.html)
    participant LibBP as Library Blueprint (@login_required)
    participant RecEng as Recommendation Engine (adaptive.py)
    participant DB as PostgreSQL DB (Attempt, Question, Rule, Material)

    Viewer->>FE: Mở trang kết quả /quiz/results?attempt_id={id} (UC-16)
    FE->>LibBP: GET /quiz/results?attempt_id={id} (@login_required)
    LibBP->>DB: SELECT Attempt & Assessment (kiểm tra chủ sở hữu hoặc vai trò Staff - BR-03)
    DB-->>LibBP: attempt & assessment (hoặc None)

    alt Không tồn tại hoặc người xem không phải chủ bài VÀ không phải Staff (BR-03)
        LibBP-->>FE: 404 Not Found ('Không tìm thấy kết quả làm bài.')
    else Chủ bài làm mở khi phiên còn thời hạn & chưa nộp (in_progress, now < deadline)
        LibBP-->>FE: 302 Redirect quay lại /quiz?id={assessment_id} để tiếp tục làm bài
    else Có quyền xem (tự chấm nếu in_progress quá hạn) -> Lời giải (BR-09) & Gợi ý (UC-21)
        LibBP->>DB: Tự chấm nếu quá hạn; SELECT AttemptAnswer, Question + options (giữ câu is_retired - BR-09)
        DB-->>LibBP: Chi tiết câu trả lời, đáp án đúng & lời giải từng câu
        LibBP->>RecEng: analyze_attempt_recommendations(attempt, assessment)
        RecEng->>DB: SELECT QuestionLesson, LearningRule sư phạm + Material & Assessment active cùng môn
        DB-->>RecEng: Liên kết bài học, quy tắc gợi ý & danh mục học liệu
        RecEng->>RecEng: Tính accuracy từng chủ đề, lọc weak_topics (<70%), khớp LearningRule & trình độ
        RecEng-->>LibBP: Trả no_review_needed (nếu 100%) hoặc PDF / đề ôn / lối tắt Thích ứng kèm reason (BR-14)
        LibBP-->>FE: 200 OK results.html (điểm, đạt/chưa đạt, lời giải từng câu & thẻ gợi ý ôn tập)
    end

    opt Xem Lịch sử làm bài & Gợi ý mới nhất trên /history và /account (UC-17, UC-21)
        Viewer->>FE: Mở /history (tự tải KPI, môn học & trang 1) hoặc lọc môn / trạng thái
        FE->>LibBP: GET /api/attempts/summary, GET /api/attempts & GET /api/recommendations
        LibBP->>DB: _finalize_expired_user_attempts(uid) + truy vấn Attempt phân trang của học viên (BR-03)
        DB-->>LibBP: Số liệu KPI tổng hợp & danh sách Attempt đã phân trang
        LibBP-->>FE: 200 OK JSON (KPI cá nhân, danh sách bài làm phân trang & gợi ý gần nhất)
    end
```

</details>

---

## 7. SD-06 — Ước lượng Trình độ (1–10) & Luyện tập Thích ứng (Adaptive Practice)

- **File nguồn & Ảnh:** [`docs/diagrams/sd6.drawio`](sd6.drawio) · [`docs/diagrams/sd6.png`](sd6.png)
- **Phạm vi:** `F-06` · `UC-18`, `UC-19` · `BR-03` (phiên riêng tư), `BR-04` (chỉ chọn câu active đủ 4 lựa chọn, 1 đáp án đúng), `BR-05` (năng lực & độ khó trong `[1.0, 10.0]`), `BR-13` (loại `excluded_ids` chống lặp câu, tự chốt `pool_exhausted` khi cạn kho hoặc hỗ trợ kết thúc sớm `finish` ngay trong phiên) · WBS `3.1`, `3.2`

![Biểu đồ Tuần tự SD-06: Ước lượng Trình độ (1–10) & Luyện tập Thích ứng](sd6.png)

<details>
<summary><b>Xem mã nguồn Mermaid <code>sequenceDiagram</code> (SD-06 — 33 bước)</b></summary>

```mermaid
sequenceDiagram
    autonumber
    actor Student as Học viên (Student)
    participant PracUI as Trình duyệt (practice.js)
    participant LibBP as Library Blueprint & Session
    participant AdaptEng as Adaptive Engine (app/common/adaptive.py)
    participant DB as PostgreSQL DB (Assessment, Question, Attempt, Answer)

    Student->>PracUI: Chọn Môn học / Bài học / Chủ đề tại /practice (UC-18)
    PracUI->>LibBP: GET /api/practice/profile?subject_id={sid}&lesson_id={lid}&topic={t}
    LibBP->>AdaptEng: estimate_user_level() từ 30 câu đã chấm gần nhất
    AdaptEng->>DB: SELECT 30 AttemptAnswer gần nhất & đếm Question active (4 options, 1 đáp án đúng - BR-04)
    DB-->>AdaptEng: Lịch sử câu trả lời & số câu hỏi hợp lệ khả dụng
    AdaptEng-->>LibBP: level [1.0..10.0], tier, available_questions
    LibBP-->>PracUI: 200 OK (level, tier, available_questions, lessons, topics)

    Student->>PracUI: Chọn số câu mục tiêu (target_count), bấm 'Bắt đầu' (UC-19)
    PracUI->>LibBP: POST /api/practice/start (X-CSRF-Token, subject_id, lesson_id, topic, target_count)
    LibBP->>AdaptEng: estimate_user_level() -> select_next_adaptive_question(level, excluded={})
    AdaptEng->>DB: SELECT Question active có độ khó sát level nhất
    DB-->>AdaptEng: Danh sách ứng viên Question hợp lệ
    AdaptEng-->>LibBP: first_q (câu sát level nhất), fallback_used
    LibBP->>DB: Lấy đề ẩn __ADAPTIVE_ENGINE__; INSERT Attempt(in_progress) + AttemptAnswer(first_q)
    DB-->>LibBP: attempt_id (lưu cấu hình vào session['adaptive_{id}'])
    LibBP-->>PracUI: 201 Created (attempt_id, current_level, fallback_used, question số 1)

    loop Trả lời từng câu -> Cập nhật năng lực -> Chọn câu kế tiếp không lặp (UC-18, UC-19, BR-13)
        Student->>PracUI: Chọn đáp án & bấm 'Kiểm tra'
        PracUI->>LibBP: POST /api/practice/{id}/answer (X-CSRF-Token, question_id, selected_option_id)
        LibBP->>AdaptEng: Chấm is_correct (BR-03) -> update_adaptive_level() ra new_level [1.0..10.0] (BR-05)
        AdaptEng->>DB: Nếu chưa đủ target_count -> select_next_adaptive_question(new_level, excluded_ids) (BR-13)
        DB-->>AdaptEng: next_question | None (nếu cạn kho câu hỏi phù hợp)
        AdaptEng-->>LibBP: new_level, level_tier, next_question | None
        alt Đạt đủ target_count hoặc cạn kho câu hỏi phù hợp (pool_exhausted) (BR-13)
            LibBP->>DB: _finalize_practice() -> UPDATE Attempt(status='completed', score) + commit()
            DB-->>LibBP: Committed
            LibBP-->>PracUI: 200 OK (lời giải, new_level, session_completed=true, results_url)
        else Chưa đủ target_count & còn câu hỏi phù hợp -> Tiếp tục phiên
            LibBP->>DB: INSERT AttemptAnswer(next_q, is_correct=None) + commit()
            DB-->>LibBP: Committed
            LibBP-->>PracUI: 200 OK (is_correct, explanation, prev_level -> new_level, next_question)
        end
        opt Học viên bấm 'Kết thúc sớm' ngay trong phiên luyện tập
            Student->>PracUI: Bấm 'Kết thúc sớm'
            PracUI->>LibBP: POST /api/practice/{id}/finish (X-CSRF-Token)
            LibBP->>DB: DELETE câu chưa trả lời; chốt 'abandoned' (0 câu) hoặc tính điểm chốt 'completed'
            DB-->>LibBP: Committed
            LibBP-->>PracUI: 200 OK (redirect_url='/practice' nếu 0 câu | results_url nếu >= 1 câu)
        end
    end
```

</details>

---

## 8. SD-07 — Quản trị Nội dung, Câu hỏi, Đề thi, `LearningRule` & Import CLI

- **File nguồn & Ảnh:** [`docs/diagrams/sd7.drawio`](sd7.drawio) · [`docs/diagrams/sd7.png`](sd7.png)
- **Phạm vi:** `F-03`, `F-07` · `UC-07`, `UC-07a`, `UC-08`, `UC-09`, `UC-10`, `UC-11`, `UC-20c` · `BR-02` (tách luồng đọc ngân hàng `@staff_required` qua `admin_read_bp` và luồng ghi `@role_required` kèm CSRF qua `admin_bp`), `BR-04` (4 lựa chọn & 1 đáp án đúng), `BR-05` (độ khó `1..10`), `BR-06` (liên kết Bài học – Nội dung cùng `subject_id`, cấm tiền tố nội bộ `__assessment_` cho quy tắc sư phạm), `BR-10` (chuẩn hóa nguồn PDF), `BR-12` (ẩn/lưu trữ thay vì xóa cứng mất lịch sử) · WBS `0.4`, `1.8`, `2.6`, `3.3`, `3.4`

![Biểu đồ Tuần tự SD-07: Quản trị Nội dung, Câu hỏi, Đề thi, LearningRule & Import CLI](sd7.png)

<details>
<summary><b>Xem mã nguồn Mermaid <code>sequenceDiagram</code> (SD-07 — 22 bước)</b></summary>

```mermaid
sequenceDiagram
    autonumber
    actor Staff as Giảng viên / Admin
    participant AdminUI as Trình duyệt (admin.js)
    participant AdminBP as Admin Read & Write BP (read_routes.py, routes.py, CSRF)
    participant Valid as Validators & Link Sync (difficulty, storage, adaptive)
    participant DB as PostgreSQL DB (Catalog, Question, Assessment, Rule)

    Staff->>AdminUI: Mở tab Quản trị (Môn học / Bài học / Tài liệu / Câu hỏi / Đề thi / Quy tắc gợi ý)
    AdminUI->>AdminBP: GET /api/admin/* (subjects, lessons, materials, questions, assessments, learning-rules)
    AdminBP->>DB: @staff_required kiểm tra User.role (BR-02) & SELECT danh mục phân trang
    DB-->>AdminBP: Danh sách thực thể & liên kết hiện có
    AdminBP-->>AdminUI: 200 OK JSON dữ liệu ngân hàng quản trị

    Staff->>AdminUI: Nhập biểu mẫu Thêm / Sửa hoặc bấm Ẩn / Hiện thực thể
    AdminUI->>AdminBP: POST / PUT / PATCH / DELETE /api/admin/* (X-CSRF-Token)
    AdminBP->>DB: get_current_user() -> đối chiếu User.role thực tế trong DB (BR-02)
    DB-->>AdminBP: current_user (role) | None

    alt Chưa đăng nhập (401), thiếu CSRF (400) hoặc role == 'student' (403) (BR-02)
        AdminBP-->>AdminUI: 401 Unauthorized / 403 Forbidden
    else Quyền teacher hoặc admin hợp lệ -> Kiểm tra ràng buộc nghiệp vụ
        AdminBP->>Valid: Chuẩn hóa material_source (BR-10), difficulty [1..10] (BR-05), 4 options (BR-04), cấm '__assessment_'
        Valid->>DB: Kiểm tra tồn tại, trùng mã & liên kết Bài học - Nội dung cùng subject_id (UC-10, BR-06)
        DB-->>Valid: Kết quả kiểm tra ràng buộc & toàn vẹn môn học
        Valid-->>AdminBP: Hợp lệ hoặc lỗi ValueError / trùng mã
        alt Vi phạm ràng buộc dữ liệu (400), không tồn tại (404) hoặc trùng mã (409)
            AdminBP-->>AdminUI: 400 / 404 / 409 Conflict (rollback & trả lý do lỗi chi tiết)
        else Hợp lệ -> Lưu thực thể & đồng bộ liên kết
            AdminBP->>DB: INSERT / UPDATE thực thể, sync_assessment_links() (hoặc ẩn is_active=False / 'archived' - BR-12) + commit()
            DB-->>AdminBP: Committed transaction
            AdminBP-->>AdminUI: 201 Created / 200 OK JSON dữ liệu vừa cập nhật
        end
    end

    opt Quản trị viên nạp dữ liệu hàng loạt từ Excel qua Flask CLI (UC-11, WBS 0.4, 2.6)
        Staff->>AdminBP: flask seed / flask import-db workbook.xlsx [--clean] (app/seed/)
        AdminBP->>DB: Nạp nguyên tử Subject -> Lesson -> Material -> Question -> Assessment
        DB-->>AdminBP: Commit toàn bộ giao dịch (hoặc rollback nếu có dòng lỗi)
        AdminBP-->>Staff: Báo cáo tổng số bản ghi nạp thành công trên CLI
    end
```

</details>

---

## 9. SD-08 — Phân quyền Vai trò Người dùng (Admin RBAC) & Thống kê Học tập

- **File nguồn & Ảnh:** [`docs/diagrams/sd8.drawio`](sd8.drawio) · [`docs/diagrams/sd8.png`](sd8.png)
- **Phạm vi:** `F-01`, `F-08` · `UC-03a` (đổi vai trò người dùng — đặc quyền riêng của `admin`), `UC-22` (Dashboard & thống kê phân tích học tập — `teacher` & `admin`) · `BR-01`, `BR-02` (đối chiếu `User.role` trực tiếp từ DB qua `@role_required(['admin'])`, sau đó `update_user_role()` chặn `target.id == current_user.id` không cho Admin tự hạ quyền chính mình) · WBS `1.8`, `3.5`

![Biểu đồ Tuần tự SD-08: Phân quyền Vai trò Người dùng (Admin RBAC) & Thống kê Học tập](sd8.png)

<details>
<summary><b>Xem mã nguồn Mermaid <code>sequenceDiagram</code> (SD-08 — 27 bước)</b></summary>

```mermaid
sequenceDiagram
    autonumber
    actor Staff as Giảng viên / Admin
    participant AdminUI as Trình duyệt (admin.js)
    participant Guard as CSRF & RBAC Guard (@staff_required, @role_required)
    participant AdminBP as Admin Read & Write BP (read_routes.py, routes.py)
    participant DB as PostgreSQL DB (User, Attempt, Question)

    Staff->>AdminUI: Mở Dashboard tổng quan hoặc Thống kê phân tích (/admin, /admin/analytics) (UC-22)
    AdminUI->>Guard: GET /api/admin/overview, /api/admin/analytics, /api/admin/attempts
    Guard->>DB: @staff_required đọc User.role trực tiếp từ DB (teacher/admin) (BR-02)
    DB-->>Guard: current_user (role) | None

    alt Chưa đăng nhập (401) hoặc không có quyền Staff (403) (BR-02)
        Guard-->>AdminUI: 401 Unauthorized / 403 Forbidden
    else Quyền Staff hợp lệ -> Chốt phiên quá hạn & tính số liệu thống kê
        Guard->>AdminBP: overview() / analytics() / attempts()
        AdminBP->>DB: finalize_all_expired_attempts() + truy vấn User, Subject, Attempt, AttemptAnswer, Question
        DB-->>AdminBP: Dữ liệu lượt làm bài & ngân hàng câu hỏi theo bộ lọc
        AdminBP->>AdminBP: Tính KPI, completion_rate, phổ điểm 5 mức, độ phủ câu hỏi & Top 15 câu/chủ đề sai cao nhất
        AdminBP-->>AdminUI: 200 OK JSON thống kê -> vẽ biểu đồ Chart.js & danh sách bài làm
    end

    opt Quản lý & Thay đổi vai trò người dùng (Đặc quyền riêng của Admin - UC-03a, BR-01, BR-02)
        AdminUI->>Guard: GET /api/admin/users?role&search&page (@staff_required)
        Guard->>AdminBP: Xác thực quyền Staff -> users()
        AdminBP->>DB: SELECT User phân trang + đếm số lượt làm bài (attempt_count)
        DB-->>AdminBP: Danh sách User kèm vai trò hiện tại
        AdminBP-->>AdminUI: 200 OK danh sách User phân trang
        Staff->>AdminUI: Chọn vai trò mới cho tài khoản & xác nhận đổi quyền
        AdminUI->>Guard: PATCH /api/admin/users/{id}/role (X-CSRF-Token, role)
        Guard->>DB: @role_required(['admin']) đọc current_user.role trực tiếp từ DB (BR-02)
        DB-->>Guard: current_user (role)
        alt Người gọi không phải Admin (role != 'admin') (BR-01, BR-02)
            Guard-->>AdminUI: 403 Forbidden ('Bạn không có quyền thực hiện thao tác này.')
        else Là Admin -> Kiểm tra tài khoản đích & cập nhật vai trò
            Guard->>AdminBP: update_user_role(user_id, role)
            AdminBP->>DB: SELECT User đích; kiểm tra target.id != current_user.id & role hợp lệ
            DB-->>AdminBP: target_user | None
            alt Không tìm thấy User (404), vai trò sai hoặc tự đổi quyền chính mình (400)
                AdminBP-->>AdminUI: 404 | hoặc 400 ('Không thể tự thay đổi vai trò của chính mình.')
            else Hợp lệ -> Lưu vai trò mới vào CSDL
                AdminBP->>DB: UPDATE users SET role = :new_role WHERE id = :id + commit()
                DB-->>AdminBP: Committed
                AdminBP-->>AdminUI: 200 OK (id, role mới — có hiệu lực tức thì ở request tiếp theo)
            end
        end
    end
```

</details>

---

## 10. Ma trận Truy vết Toàn diện (`Sequence Diagram ↔ Use Case ↔ Business Rules ↔ WBS ↔ Mã nguồn`)

| Mã SD | Tên Biểu đồ Tuần tự | Phân hệ | Use Case bao phủ | Quy tắc nghiệp vụ | WBS | Route / Hàm xử lý thực tế trong `app/` & `js/` |
|---|---|---|---|---|---|---|
| **SD-01** | Đăng ký, Đăng nhập, Quản lý Phiên & Bảo vệ CSRF/RBAC | `F-01` | `UC-01`, `UC-02`, `UC-03` | `BR-01`, `BR-02` | `1.6` | `GET /login`, `GET /register`, `GET /api/csrf`, `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me` (`app/auth/routes.py`, `app/common/csrf.py`, `app/common/decorators.py`, `js/auth.js`) |
| **SD-02** | Tra cứu Kho Học liệu & Đọc PDF Bảo mật qua Signed URL | `F-02`, `F-07` | `UC-04`, `UC-05`, `UC-05a`, `UC-06`, `UC-20a` | `BR-10`, `BR-11` | `1.7`, `1.9`, `3.3` | `GET /account`, `GET /api/subjects`, `GET /api/lessons`, `GET /api/materials*`, `GET /api/assessments*`, `GET /api/assessments/<id>/resources`, `GET /reading`, `GET /api/materials/<id>/file`, `create_pdf_url`, `legacy_pdf_url` (`app/subject_routes.py`, `app/library/routes.py`, `app/common/material_storage.py`, `js/account.js`) |
| **SD-03** | Bắt đầu / Tiếp tục Làm bài thi & Tự động Lưu đáp án (Autosave) | `F-04` | `UC-12`, `UC-13` | `BR-03`, `BR-08` | `2.1`, `2.2`, `2.3` | `GET /quiz` (`retake=1`), `POST /api/attempts/<id>/answers` (`dirtyAnswers` batch & single save) (`app/library/routes.py`, `js/quiz.js`, `templates/quiz.html`) |
| **SD-04** | Giám sát Thời hạn, Tự động Đóng phiên & Chấm điểm Phía Server | `F-04` | `UC-14`, `UC-15` | `BR-03`, `BR-07`, `BR-08` | `2.3`, `2.4` | `POST /api/attempts/<id>/submit`, `POST /quiz` (HTML Form fallback), `_grade_and_finalize_attempt`, `_finalize_expired_user_attempts`, `finalize_all_expired_attempts` (`app/library/routes.py`, `js/quiz.js`) |
| **SD-05** | Kết quả Chi tiết, Lịch sử Cá nhân & Gợi ý Ôn tập `LearningRule` | `F-05`, `F-07` | `UC-16`, `UC-17`, `UC-20b`, `UC-21` | `BR-03`, `BR-09`, `BR-12`, `BR-14` | `2.5`, `3.4` | `GET /quiz/results`, `GET /history`, `GET /api/attempts`, `GET /api/attempts/summary`, `GET /api/recommendations`, `GET /api/attempts/<id>/recommendations`, `analyze_attempt_recommendations` (`app/library/routes.py`, `app/common/adaptive.py`) |
| **SD-06** | Ước lượng Trình độ (1–10) & Luyện tập Thích ứng (Adaptive Practice) | `F-06` | `UC-18`, `UC-19` | `BR-03`, `BR-04`, `BR-05`, `BR-13` | `3.1`, `3.2` | `GET /practice`, `GET /api/practice/profile`, `POST /api/practice/start`, `POST /api/practice/<id>/answer`, `POST /api/practice/<id>/finish`, `estimate_user_level`, `update_adaptive_level`, `select_next_adaptive_question` (`app/library/routes.py`, `app/common/adaptive.py`, `js/practice.js`) |
| **SD-07** | Quản trị Nội dung, Câu hỏi, Đề thi, `LearningRule` & Import CLI | `F-03`, `F-07` | `UC-07`, `UC-07a`, `UC-08`, `UC-09`, `UC-10`, `UC-11`, `UC-20c` | `BR-02`, `BR-04`, `BR-05`, `BR-06`, `BR-10`, `BR-12` | `0.4`, `1.8`, `2.6`, `3.3`, `3.4` | `/api/admin/subjects*`, `/api/admin/lessons*`, `/api/admin/materials*`, `/api/admin/questions*`, `/api/admin/assessments*`, `/api/admin/learning-rules*`, `sync_assessment_links`, `flask seed`, `flask import-db` (`app/admin/routes.py`, `app/admin/read_routes.py`, `app/common/adaptive.py`, `app/seed/`, `js/admin.js`) |
| **SD-08** | Phân quyền Vai trò Người dùng (Admin RBAC) & Thống kê Học tập | `F-01`, `F-08` | `UC-03a`, `UC-22` | `BR-01`, `BR-02` | `1.8`, `3.5` | `GET /admin`, `GET /admin/analytics`, `GET /api/admin/overview`, `GET /api/admin/analytics`, `GET /api/admin/attempts`, `GET /api/admin/users`, `PATCH /api/admin/users/<id>/role` (`app/admin/read_routes.py`, `app/admin/routes.py`, `app/common/read_access.py`, `js/admin.js`) |
