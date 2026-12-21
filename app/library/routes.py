from datetime import timedelta, timezone

from flask import Blueprint, g, redirect, render_template, request, send_from_directory, session, url_for
from sqlalchemy import delete, func, or_, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import selectinload

from config import ROOT
from app.common.adaptive import (
    ADAPTIVE_MARKER,
    ASSESSMENT_LESSON_PREFIX,
    ASSESSMENT_MATERIAL_PREFIX,
    analyze_attempt_recommendations,
    estimate_user_level,
    get_assessment_links_batch,
    get_or_create_adaptive_assessment,
    is_usable_question,
    level_tier_label,
    select_next_adaptive_question,
    update_adaptive_level,
)
from app.common.decorators import get_current_user, login_required, role_required
from app.common.difficulty import parse_difficulty
from app.common.material_storage import (
    StorageError,
    append_download_param,
    create_pdf_url,
    inspect_material_source,
    legacy_pdf_url,
    local_pdf_exists,
    local_pdf_relpath,
    private_response,
    safe_pdf_filename,
)
from app.common.model_registry import get_model
from app.common.pagination import get_page_args, pagination_data
from app.common.responses import error_response, success_response
from app.extensions import db
from app.models.schema import utcnow
from app.notebook.constants import (
    REMEDIATION_MARKER,
    not_remediation_assessment_expr,
)
from app.notebook.review_service import apply_attempt_progress


library_bp = Blueprint("library", __name__)


def _ensure_utc(dt):
    if dt is None:
        return utcnow()
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _assessment_active_questions(assessment):
    return sorted(
        [aq for aq in assessment.assessment_questions if aq.question and aq.question.is_active],
        key=lambda item: item.order_num,
    )


def _attempt_deadline(attempt, assessment):
    return _ensure_utc(attempt.start_time) + timedelta(minutes=assessment.duration_minutes)


def _grade_and_finalize_attempt(attempt, assessment, answers_payload=None, now=None):
    if attempt.status == "completed":
        return attempt

    AttemptAnswer = get_model("AttemptAnswer")
    aqs = _assessment_active_questions(assessment)
    existing_answers = db.session.scalars(
        select(AttemptAnswer).where(AttemptAnswer.attempt_id == attempt.id)
    ).all()
    answer_map = {ans.question_id: ans for ans in existing_answers}

    if answers_payload:
        aq_by_qid = {aq.question.id: aq.question for aq in aqs}
        for qid, opt_id in answers_payload.items():
            q = aq_by_qid.get(qid)
            if q is None:
                continue
            valid_opt_id = None
            if opt_id is not None:
                matching = next((opt for opt in q.options if opt.id == opt_id), None)
                if matching is not None:
                    valid_opt_id = matching.id
            ans_row = answer_map.get(qid)
            if ans_row is None:
                ans_row = AttemptAnswer(
                    attempt_id=attempt.id,
                    question_id=qid,
                    selected_option_id=valid_opt_id,
                    is_correct=None,
                )
                db.session.add(ans_row)
                answer_map[qid] = ans_row
            else:
                ans_row.selected_option_id = valid_opt_id

    correct_count = 0
    total_points = sum(aq.points for aq in aqs) or float(len(aqs)) or 1.0
    earned_points = 0.0

    for aq in aqs:
        q = aq.question
        ans_row = answer_map.get(q.id)
        if ans_row is None:
            ans_row = AttemptAnswer(
                attempt_id=attempt.id,
                question_id=q.id,
                selected_option_id=None,
                is_correct=False,
            )
            db.session.add(ans_row)
            answer_map[q.id] = ans_row
        is_correct = False
        if ans_row.selected_option_id is not None:
            matching_opt = next(
                (opt for opt in q.options if opt.id == ans_row.selected_option_id), None
            )
            if matching_opt and matching_opt.is_correct:
                is_correct = True
        ans_row.is_correct = is_correct
        if is_correct:
            correct_count += 1
            earned_points += aq.points

    attempt.total_questions = len(aqs)
    attempt.correct_answers = correct_count
    attempt.score = round((earned_points / total_points) * 100, 1) if aqs else 0.0
    attempt.status = "completed"
    current_time = _ensure_utc(now or utcnow())
    start_utc = _ensure_utc(attempt.start_time)
    attempt.submit_time = current_time if current_time >= start_utc else start_utc
    db.session.flush()
    apply_attempt_progress(attempt.id, commit=False)
    db.session.commit()
    return attempt


def _finalize_expired_user_attempts(user_id):
    Attempt = get_model("Attempt")
    Assessment = get_model("Assessment")
    in_progress = db.session.scalars(
        select(Attempt).where(Attempt.user_id == user_id, Attempt.status == "in_progress")
    ).all()
    if not in_progress:
        return
    now = utcnow()
    for att in in_progress:
        assess = db.session.get(Assessment, att.assessment_id)
        if assess is None or assess.description == REMEDIATION_MARKER:
            continue
        deadline = _attempt_deadline(att, assess)
        if now >= deadline:
            _grade_and_finalize_attempt(att, assess, now=deadline)


def finalize_all_expired_attempts():
    Attempt = get_model("Attempt")
    Assessment = get_model("Assessment")
    in_progress = db.session.scalars(
        select(Attempt).where(Attempt.status == "in_progress")
    ).all()
    if not in_progress:
        return 0
    now = utcnow()
    finalized = 0
    for att in in_progress:
        assess = db.session.get(Assessment, att.assessment_id)
        if assess is None or assess.description == REMEDIATION_MARKER:
            continue
        deadline = _attempt_deadline(att, assess)
        if now >= deadline:
            _grade_and_finalize_attempt(att, assess, now=deadline)
            finalized += 1
    return finalized


@library_bp.get("/account")
@login_required
def learner_page():
    return render_template("account.html", user=g.current_user)


@library_bp.get("/history")
@login_required
def history_page():
    return render_template("history.html", user=g.current_user)


@library_bp.get("/practice")
@login_required
def practice_page():
    return render_template(
        "practice.html",
        user=g.current_user,
        initial_subject_id=request.args.get("subject_id", ""),
        initial_lesson_id=request.args.get("lesson_id", ""),
        initial_topic=request.args.get("topic", ""),
    )


def _wants_json_response():
    best = request.accept_mimetypes.best_match(["application/json", "text/html"])
    return (
        best == "application/json"
        and request.accept_mimetypes["application/json"] > request.accept_mimetypes["text/html"]
    )


def _render_reading_error(status, title, message, hint=None):
    if _wants_json_response():
        return error_response(message, status=status)
    return (
        render_template(
            "material_reader.html",
            material=None,
            reader=None,
            error_state={
                "status": status,
                "title": title,
                "message": message,
                "hint": hint,
            },
            user=g.current_user,
        ),
        status,
    )


def _assessment_type_label(assess_type):
    return {
        "quiz": "Bài kiểm tra ngắn",
        "exam": "Đề thi tổng hợp",
        "practice": "Bài luyện tập",
    }.get(assess_type, "Đề ôn tập")


def _build_material_reader_context(material, user):
    Lesson = get_model("Lesson")
    LessonMaterial = get_model("LessonMaterial")
    Question = get_model("Question")
    QuestionLesson = get_model("QuestionLesson")
    Assessment = get_model("Assessment")
    AssessmentQuestion = get_model("AssessmentQuestion")
    LearningRule = get_model("LearningRule")
    Material = get_model("Material")

    linked_lessons = db.session.scalars(
        select(Lesson)
        .join(LessonMaterial, LessonMaterial.lesson_id == Lesson.id)
        .where(
            LessonMaterial.material_id == material.id,
            Lesson.status == "published",
        )
        .order_by(LessonMaterial.order_num.asc(), Lesson.order_num.asc(), Lesson.id.asc())
    ).all()
    linked_lesson_ids = [lesson.id for lesson in linked_lessons]
    primary_lesson = linked_lessons[0] if linked_lessons else None

    if material.title and material.title.strip():
        display_title = material.title.strip()
    elif linked_lessons:
        if len(linked_lessons) == 1:
            display_title = f"{linked_lessons[0].code}: {linked_lessons[0].title}"
        else:
            codes = " & ".join(
                l.code.split("-")[-1] if idx > 0 else l.code
                for idx, l in enumerate(linked_lessons)
            )
            titles = " & ".join(l.title for l in linked_lessons)
            display_title = f"{codes}: {titles}"
    else:
        display_title = "Tài liệu học tập"

    difficulty_value = float(material.difficulty)
    difficulty_display = f"{difficulty_value:g}"
    difficulty_tier = level_tier_label(difficulty_value)
    created_at_display = (
        material.created_at.strftime("%d/%m/%Y") if material.created_at else None
    )

    source_info = inspect_material_source(material)
    file_url = url_for("library.material_file", material_id=material.id)
    download_url = url_for("library.material_file", material_id=material.id, download=1)

    subject_questions = db.session.scalars(
        select(Question)
        .options(selectinload(Question.options))
        .where(Question.subject_id == material.subject_id, Question.is_active.is_(True))
    ).all()
    usable_qids = {q.id for q in subject_questions if is_usable_question(q)}
    subject_question_count = len(usable_qids)

    primary_lesson_q_count = 0
    if primary_lesson is not None and usable_qids:
        primary_qids = set(
            db.session.scalars(
                select(QuestionLesson.question_id).where(
                    QuestionLesson.lesson_id == primary_lesson.id,
                    QuestionLesson.question_id.in_(usable_qids),
                )
            ).all()
        )
        primary_lesson_q_count = len(primary_qids)

    if primary_lesson is not None and primary_lesson_q_count > 0:
        practice_lesson_id = primary_lesson.id
        practice_url = url_for(
            "library.practice_page",
            subject_id=material.subject_id,
            lesson_id=primary_lesson.id,
        )
        practice_scope_label = f"{primary_lesson.code} — {primary_lesson.title}"
        practice_available_questions = primary_lesson_q_count
    else:
        practice_lesson_id = None
        practice_url = url_for("library.practice_page", subject_id=material.subject_id)
        practice_scope_label = material.subject.name
        practice_available_questions = subject_question_count

    level_info = estimate_user_level(
        user.id,
        material.subject_id,
        lesson_id=practice_lesson_id,
    )

    # Related active assessments (direct material link -> lesson link -> same subject)
    candidate_assessments = db.session.scalars(
        select(Assessment)
        .where(
            Assessment.subject_id == material.subject_id,
            Assessment.is_active.is_(True),
            or_(Assessment.description.is_(None), Assessment.description != ADAPTIVE_MARKER),
        )
        .order_by(Assessment.id.asc())
    ).all()

    related_assessments = []
    if candidate_assessments:
        cand_ids = [a.id for a in candidate_assessments]
        q_counts = dict(
            db.session.execute(
                select(AssessmentQuestion.assessment_id, func.count(AssessmentQuestion.id))
                .join(Question, Question.id == AssessmentQuestion.question_id)
                .where(
                    AssessmentQuestion.assessment_id.in_(cand_ids),
                    Question.is_active.is_(True),
                )
                .group_by(AssessmentQuestion.assessment_id)
            ).all()
        )

        direct_aids = set()
        lesson_rule_aids = set()
        internal_rules = db.session.scalars(
            select(LearningRule).where(
                LearningRule.subject_id == material.subject_id,
                or_(
                    LearningRule.target_material_id == material.id,
                    LearningRule.trigger_condition.like(f"{ASSESSMENT_LESSON_PREFIX}%"),
                ),
            )
        ).all()
        for rule in internal_rules:
            tc = rule.trigger_condition or ""
            if tc.startswith(ASSESSMENT_MATERIAL_PREFIX) and rule.target_material_id == material.id:
                try:
                    direct_aids.add(int(tc[len(ASSESSMENT_MATERIAL_PREFIX):]))
                except ValueError:
                    pass
            elif linked_lesson_ids and tc.startswith(ASSESSMENT_LESSON_PREFIX):
                parts = tc[len(ASSESSMENT_LESSON_PREFIX):].split(":", 1)
                if len(parts) == 2:
                    try:
                        aid, lid = int(parts[0]), int(parts[1])
                        if lid in linked_lesson_ids:
                            lesson_rule_aids.add(aid)
                    except ValueError:
                        pass

        lesson_q_aids = set()
        if linked_lesson_ids:
            lesson_q_aids = set(
                db.session.scalars(
                    select(AssessmentQuestion.assessment_id)
                    .join(QuestionLesson, QuestionLesson.question_id == AssessmentQuestion.question_id)
                    .where(
                        AssessmentQuestion.assessment_id.in_(cand_ids),
                        QuestionLesson.lesson_id.in_(linked_lesson_ids),
                    )
                    .distinct()
                ).all()
            )

        ranked = []
        for assess in candidate_assessments:
            q_cnt = int(q_counts.get(assess.id, 0))
            if assess.id in direct_aids:
                priority = 0
                reason = "Gắn trực tiếp với tài liệu này"
            elif assess.id in lesson_rule_aids or assess.id in lesson_q_aids:
                priority = 1
                reason = "Cùng bài học với tài liệu"
            else:
                priority = 2
                reason = f"Cùng môn {material.subject.name}"
            ranked.append((0 if q_cnt > 0 else 1, priority, assess.id, assess, q_cnt, reason))

        ranked.sort(key=lambda item: (item[0], item[1], item[2]))
        for _, _, _, assess, q_cnt, reason in ranked[:3]:
            related_assessments.append(
                {
                    "id": assess.id,
                    "title": assess.title,
                    "type": assess.type,
                    "type_label": _assessment_type_label(assess.type),
                    "duration_minutes": assess.duration_minutes,
                    "pass_score": assess.pass_score,
                    "question_count": q_cnt,
                    "match_reason": reason,
                    "quiz_url": url_for("library.quiz_page", id=assess.id),
                }
            )

    # Related active materials in same lessons / same subject
    sibling_materials = db.session.scalars(
        select(Material)
        .where(
            Material.subject_id == material.subject_id,
            Material.is_active.is_(True),
            Material.id != material.id,
        )
        .order_by(Material.id.asc())
    ).all()
    same_lesson_mids = set()
    if linked_lesson_ids and sibling_materials:
        same_lesson_mids = set(
            db.session.scalars(
                select(LessonMaterial.material_id).where(
                    LessonMaterial.lesson_id.in_(linked_lesson_ids),
                    LessonMaterial.material_id != material.id,
                )
            ).all()
        )
    sibling_materials.sort(key=lambda m: (0 if m.id in same_lesson_mids else 1, m.id))
    related_materials = [
        {
            "id": item.id,
            "title": (item.title or "").strip() or f"Tài liệu #{item.id}",
            "difficulty_display": f"{float(item.difficulty):g}",
            "difficulty_tier": level_tier_label(item.difficulty),
            "same_lesson": item.id in same_lesson_mids,
            "reading_url": url_for("library.reading_page", id=item.id),
        }
        for item in sibling_materials[:4]
    ]

    library_filter_url = (
        url_for("library.learner_page") + f"?lesson_id={primary_lesson.id}#courses"
        if primary_lesson is not None
        else url_for("library.learner_page") + f"?subject_id={material.subject_id}#courses"
    )

    return {
        "display_title": display_title,
        "difficulty_value": difficulty_value,
        "difficulty_display": difficulty_display,
        "difficulty_tier": difficulty_tier,
        "created_at_display": created_at_display,
        "lessons": [
            {
                "id": lesson.id,
                "code": lesson.code,
                "title": lesson.title,
                "objectives": lesson.objectives,
                "filter_url": url_for("library.learner_page") + f"?lesson_id={lesson.id}#courses",
                "practice_url": url_for(
                    "library.practice_page",
                    subject_id=material.subject_id,
                    lesson_id=lesson.id,
                ),
            }
            for lesson in linked_lessons
        ],
        "primary_lesson": primary_lesson,
        "file_url": file_url,
        "download_url": download_url,
        "download_filename": source_info["download_filename"],
        "source_kind": source_info["source_kind"],
        "source_label": source_info["source_label"],
        "initial_file_error": source_info["initial_error"],
        "practice_cta": {
            "url": practice_url,
            "scope_label": practice_scope_label,
            "is_lesson_scoped": practice_lesson_id is not None,
            "available_questions": practice_available_questions,
            "subject_questions": subject_question_count,
            "user_level": level_info["level"],
            "user_tier": level_info["tier"],
            "answered_count": level_info["answered_count"],
        },
        "related_assessments": related_assessments,
        "related_materials": related_materials,
        "library_filter_url": library_filter_url,
    }


@library_bp.get("/reading")
@login_required
def reading_page():
    raw_id = (request.args.get("id") or "").strip()
    try:
        material_id = int(raw_id)
        if material_id <= 0:
            raise ValueError("Invalid material id")
    except ValueError:
        return _render_reading_error(
            400,
            "Thiếu hoặc sai mã tài liệu",
            "Liên kết mở tài liệu không hợp lệ hoặc thiếu tham số mã tài liệu.",
            "Vui lòng quay lại kho học tập và chọn một tài liệu để mở trình đọc PDF.",
        )

    try:
        Material = get_model("Material")
        material = db.session.get(Material, material_id)
    except RuntimeError:
        return _render_reading_error(
            503,
            "Hệ thống tài liệu tạm thời chưa sẵn sàng",
            "Dịch vụ cơ sở dữ liệu hoặc mô hình tài liệu hiện chưa sẵn sàng để phục vụ.",
            "Vui lòng thử tải lại trang sau ít phút hoặc quay lại kho học tập.",
        )
    except SQLAlchemyError:
        db.session.rollback()
        return _render_reading_error(
            503,
            "Không thể kết nối cơ sở dữ liệu tài liệu",
            "Máy chủ đang tạm thời gián đoạn khi truy xuất thông tin tài liệu.",
            "Hãy thử tải lại trang sau giây lát hoặc báo cho quản trị viên nếu lỗi tiếp diễn.",
        )

    if (
        material is None
        or not material.is_active
        or not material.subject
        or not material.subject.is_active
    ):
        return _render_reading_error(
            404,
            "Không tìm thấy tài liệu",
            "Tài liệu bạn yêu cầu không tồn tại, đã bị tạm ẩn hoặc môn học tương ứng đang ngừng kích hoạt.",
            "Hãy quay lại kho học tập để chọn tài liệu khác hoặc chuyển sang luyện tập thích ứng.",
        )

    try:
        reader_ctx = _build_material_reader_context(material, g.current_user)
    except (RuntimeError, SQLAlchemyError):
        db.session.rollback()
        return _render_reading_error(
            503,
            "Không thể tải dữ liệu trình đọc PDF",
            "Hệ thống gặp sự cố tạm thời khi tổng hợp metadata và gợi ý luyện tập cho tài liệu.",
            "Vui lòng thử tải lại trang sau ít phút.",
        )

    return render_template(
        "material_reader.html",
        material=material,
        reader=reader_ctx,
        error_state=None,
        user=g.current_user,
    )


@library_bp.get("/api/materials/<int:material_id>/file")
@private_response
@login_required
def material_file(material_id):
    try:
        Material = get_model("Material")
    except RuntimeError as exc:
        return error_response(str(exc), status=503)

    material = db.session.get(Material, material_id)
    # Current library policy: every signed-in role may read active content.
    if (
        material is None
        or not material.is_active
        or not material.subject
        or not material.subject.is_active
    ):
        return error_response("Material not found.", status=404)

    is_download = request.args.get("download", "").strip().lower() in {"1", "true", "yes"}
    try:
        if material.storage_path:
            target = create_pdf_url(material.storage_bucket, material.storage_path)
            if is_download:
                target = append_download_param(
                    target,
                    safe_pdf_filename(material.title, material.storage_path),
                )
            return redirect(target)

        target = legacy_pdf_url(material.file_url)
        relpath = local_pdf_relpath(material.file_url)
        if relpath is not None:
            if not local_pdf_exists(relpath):
                return error_response("PDF file was not found on server.", status=404)
            if is_download:
                return send_from_directory(
                    ROOT / "pdf",
                    relpath,
                    as_attachment=True,
                    download_name=safe_pdf_filename(material.title, relpath),
                )
        return redirect(target)
    except StorageError as error:
        return error_response(str(error), status=error.status)
    except ValueError:
        return error_response("Invalid material storage location.", status=404)


@library_bp.route("/quiz", methods=["GET", "POST"])
@login_required
def quiz_page():
    try:
        assessment_id = int(request.args.get("id", ""))
        Assessment = get_model("Assessment")
        Attempt = get_model("Attempt")
        AttemptAnswer = get_model("AttemptAnswer")
    except (ValueError, TypeError):
        return error_response("Thiếu hoặc sai mã đề thi.", status=400)
    except RuntimeError as exc:
        return error_response(str(exc), status=503)

    assessment = db.session.get(Assessment, assessment_id)
    if assessment is None or not assessment.is_active or not assessment.subject or not assessment.subject.is_active:
        return error_response("Không tìm thấy đề thi.", status=404)

    aqs = _assessment_active_questions(assessment)

    if request.method == "POST":
        form_attempt_id = request.form.get("attempt_id")
        attempt = None
        if form_attempt_id:
            try:
                candidate = db.session.get(Attempt, int(form_attempt_id))
                if (
                    candidate is not None
                    and candidate.user_id == g.current_user.id
                    and candidate.assessment_id == assessment.id
                ):
                    attempt = candidate
            except (ValueError, TypeError):
                attempt = None

        if attempt is None:
            attempt = db.session.scalar(
                select(Attempt)
                .where(
                    Attempt.user_id == g.current_user.id,
                    Attempt.assessment_id == assessment.id,
                    Attempt.status == "in_progress",
                )
                .order_by(Attempt.id.desc())
            )

        if attempt is not None and attempt.status == "completed":
            return redirect(url_for("library.quiz_results", attempt_id=attempt.id))

        now = utcnow()
        if attempt is None or attempt.status != "in_progress":
            attempt = Attempt(
                user_id=g.current_user.id,
                assessment_id=assessment.id,
                total_questions=len(aqs),
                correct_answers=0,
                score=None,
                start_time=now,
                status="in_progress",
            )
            db.session.add(attempt)
            db.session.flush()

        deadline = _attempt_deadline(attempt, assessment)
        if now > deadline:
            _grade_and_finalize_attempt(attempt, assessment, answers_payload=None, now=deadline)
            return redirect(url_for("library.quiz_results", attempt_id=attempt.id, auto_submitted=1))

        answers_payload = {}
        for aq in aqs:
            q = aq.question
            selected_str = request.form.get(f"question_{q.id}")
            if selected_str:
                try:
                    answers_payload[q.id] = int(selected_str)
                except (ValueError, TypeError):
                    pass

        _grade_and_finalize_attempt(attempt, assessment, answers_payload=answers_payload)
        return redirect(url_for("library.quiz_results", attempt_id=attempt.id))

    retake = request.args.get("retake") == "1"
    attempt = db.session.scalar(
        select(Attempt)
        .where(
            Attempt.user_id == g.current_user.id,
            Attempt.assessment_id == assessment.id,
            Attempt.status == "in_progress",
        )
        .order_by(Attempt.id.desc())
    )

    now = utcnow()
    if attempt is not None:
        deadline = _attempt_deadline(attempt, assessment)
        if now >= deadline:
            _grade_and_finalize_attempt(attempt, assessment, now=deadline)
            if not retake:
                return redirect(
                    url_for("library.quiz_results", attempt_id=attempt.id, auto_submitted=1)
                )
            attempt = None
        elif retake:
            attempt.status = "abandoned"
            start_utc = _ensure_utc(attempt.start_time)
            attempt.submit_time = now if now >= start_utc else start_utc
            db.session.commit()
            attempt = None

    if attempt is None and aqs:
        attempt = Attempt(
            user_id=g.current_user.id,
            assessment_id=assessment.id,
            total_questions=len(aqs),
            correct_answers=0,
            score=None,
            start_time=now,
            status="in_progress",
        )
        db.session.add(attempt)
        db.session.commit()

    saved_answers = {}
    remaining_seconds = assessment.duration_minutes * 60
    deadline_iso = None
    if attempt is not None:
        rows = db.session.scalars(
            select(AttemptAnswer).where(AttemptAnswer.attempt_id == attempt.id)
        ).all()
        saved_answers = {
            row.question_id: row.selected_option_id
            for row in rows
            if row.selected_option_id is not None
        }
        deadline = _attempt_deadline(attempt, assessment)
        remaining_seconds = max(0, int((deadline - utcnow()).total_seconds()))
        deadline_iso = deadline.isoformat()

    assessment_resources = get_assessment_links_batch([assessment.id], active_only=True).get(
        assessment.id, {}
    )
    return render_template(
        "quiz.html",
        assessment=assessment,
        aqs=aqs,
        user=g.current_user,
        attempt=attempt,
        saved_answers=saved_answers,
        remaining_seconds=remaining_seconds,
        deadline_iso=deadline_iso,
        assessment_resources=assessment_resources,
    )


@library_bp.post("/api/attempts/<int:attempt_id>/answers")
@login_required
def save_attempt_answers(attempt_id):
    try:
        Attempt = get_model("Attempt")
        Assessment = get_model("Assessment")
        AttemptAnswer = get_model("AttemptAnswer")
    except RuntimeError as exc:
        return error_response(str(exc), status=503)

    attempt = db.session.get(Attempt, attempt_id)
    if attempt is None or attempt.user_id != g.current_user.id:
        return error_response("Không tìm thấy phiên làm bài.", status=404)

    if attempt.status == "completed":
        return error_response(
            "Bài thi đã được nộp.",
            status=409,
            data={"redirect_url": url_for("library.quiz_results", attempt_id=attempt.id)},
        )
    if attempt.status != "in_progress":
        return error_response("Phiên làm bài không còn hiệu lực.", status=400)

    assessment = db.session.get(Assessment, attempt.assessment_id)
    if assessment is None:
        return error_response("Không tìm thấy đề thi tương ứng.", status=404)
    if assessment.description == REMEDIATION_MARKER:
        return error_response("Phiên ôn tập sổ tay không dùng endpoint đề thi thường.", status=400)

    now = utcnow()
    deadline = _attempt_deadline(attempt, assessment)
    if now >= deadline:
        _grade_and_finalize_attempt(attempt, assessment, now=deadline)
        return success_response(
            {
                "expired": True,
                "redirect_url": url_for(
                    "library.quiz_results", attempt_id=attempt.id, auto_submitted=1
                ),
            },
            "Đã hết thời gian làm bài, hệ thống đã tự động nộp bài.",
        )

    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return error_response("Request body phải là JSON.", status=400)

    if "answers" in body and isinstance(body["answers"], list):
        raw_items = body["answers"]
    elif "question_id" in body:
        raw_items = [
            {
                "question_id": body.get("question_id"),
                "selected_option_id": body.get("selected_option_id"),
            }
        ]
    else:
        return error_response("Thiếu dữ liệu câu trả lời.", status=400)

    aqs = _assessment_active_questions(assessment)
    aq_by_qid = {aq.question.id: aq.question for aq in aqs}
    existing_map = {
        row.question_id: row
        for row in db.session.scalars(
            select(AttemptAnswer).where(AttemptAnswer.attempt_id == attempt.id)
        ).all()
    }

    for item in raw_items:
        if not isinstance(item, dict):
            return error_response("Định dạng đáp án không hợp lệ.", status=400)
        try:
            qid = int(item.get("question_id"))
        except (ValueError, TypeError):
            return error_response("question_id không hợp lệ.", status=400)
        q = aq_by_qid.get(qid)
        if q is None:
            return error_response("Câu hỏi không thuộc đề thi này.", status=400)

        raw_opt = item.get("selected_option_id")
        valid_opt_id = None
        if raw_opt is not None and raw_opt != "":
            try:
                opt_val = int(raw_opt)
            except (ValueError, TypeError):
                return error_response("selected_option_id không hợp lệ.", status=400)
            matching_opt = next((opt for opt in q.options if opt.id == opt_val), None)
            if matching_opt is None:
                return error_response("Đáp án không thuộc câu hỏi này.", status=400)
            valid_opt_id = matching_opt.id

        row = existing_map.get(qid)
        if row is None:
            row = AttemptAnswer(
                attempt_id=attempt.id,
                question_id=qid,
                selected_option_id=valid_opt_id,
                is_correct=None,
            )
            db.session.add(row)
            existing_map[qid] = row
        else:
            row.selected_option_id = valid_opt_id
            row.is_correct = None

    db.session.commit()
    saved_count = sum(1 for row in existing_map.values() if row.selected_option_id is not None)
    remaining_seconds = max(0, int((deadline - utcnow()).total_seconds()))
    return success_response(
        {
            "saved": True,
            "saved_count": saved_count,
            "remaining_seconds": remaining_seconds,
            "saved_at": utcnow().isoformat(),
        },
        "Đã lưu câu trả lời.",
    )


@library_bp.post("/api/attempts/<int:attempt_id>/submit")
@login_required
def submit_attempt(attempt_id):
    try:
        Attempt = get_model("Attempt")
        Assessment = get_model("Assessment")
    except RuntimeError as exc:
        return error_response(str(exc), status=503)

    attempt = db.session.get(Attempt, attempt_id)
    if attempt is None or attempt.user_id != g.current_user.id:
        return error_response("Không tìm thấy phiên làm bài.", status=404)

    assessment = db.session.get(Assessment, attempt.assessment_id)
    if assessment is None:
        return error_response("Không tìm thấy đề thi tương ứng.", status=404)
    if assessment.description == REMEDIATION_MARKER:
        return error_response("Phiên ôn tập sổ tay không dùng endpoint nộp đề thi thường.", status=400)

    body = request.get_json(silent=True) or {}
    auto_submitted = bool(body.get("auto_submitted")) if isinstance(body, dict) else False

    if attempt.status == "completed":
        return success_response(
            {
                "attempt_id": attempt.id,
                "score": float(attempt.score or 0.0),
                "correct_answers": attempt.correct_answers,
                "total_questions": attempt.total_questions,
                "is_passed": (attempt.score or 0.0) >= assessment.pass_score,
                "redirect_url": url_for("library.quiz_results", attempt_id=attempt.id),
            },
            "Bài thi đã được nộp trước đó.",
        )
    if attempt.status != "in_progress":
        return error_response("Không thể nộp phiên làm bài này.", status=400)

    now = utcnow()
    deadline = _attempt_deadline(attempt, assessment)
    is_expired = now > deadline

    answers_payload = {}
    if not is_expired and isinstance(body, dict) and isinstance(body.get("answers"), dict):
        for k, v in body["answers"].items():
            try:
                qid = int(k)
                opt_id = int(v) if v is not None and v != "" else None
                answers_payload[qid] = opt_id
            except (ValueError, TypeError):
                pass

    _grade_and_finalize_attempt(
        attempt,
        assessment,
        answers_payload=answers_payload if not is_expired else None,
        now=deadline if is_expired else now,
    )
    redirect_params = {"attempt_id": attempt.id}
    if auto_submitted or is_expired:
        redirect_params["auto_submitted"] = 1

    return success_response(
        {
            "attempt_id": attempt.id,
            "score": float(attempt.score or 0.0),
            "correct_answers": attempt.correct_answers,
            "total_questions": attempt.total_questions,
            "is_passed": (attempt.score or 0.0) >= assessment.pass_score,
            "redirect_url": url_for("library.quiz_results", **redirect_params),
        },
        "Đã nộp bài và chấm điểm thành công.",
    )


@library_bp.get("/quiz/results")
@login_required
def quiz_results():
    try:
        attempt_id = int(request.args.get("attempt_id", ""))
        Attempt = get_model("Attempt")
        Assessment = get_model("Assessment")
        AttemptAnswer = get_model("AttemptAnswer")
        User = get_model("User")
    except (ValueError, TypeError):
        return error_response("Thiếu hoặc sai mã kết quả làm bài.", status=400)
    except RuntimeError as exc:
        return error_response(str(exc), status=503)

    attempt = db.session.get(Attempt, attempt_id)
    is_staff = g.current_user.role in {"admin", "teacher"}
    if attempt is None or (attempt.user_id != g.current_user.id and not is_staff):
        return error_response("Không tìm thấy kết quả làm bài.", status=404)

    assessment = db.session.get(Assessment, attempt.assessment_id)
    if assessment is None:
        return error_response("Không tìm thấy đề thi tương ứng.", status=404)
    if assessment.description == REMEDIATION_MARKER and attempt.user_id == g.current_user.id:
        rem_sess = getattr(attempt, "remediation_session", None)
        if rem_sess is not None:
            return redirect(url_for("notebook.remediation_page", session_id=rem_sess.id))
        return error_response("Phiên ôn tập sổ tay không dùng trang kết quả đề thi thường.", status=400)
    if assessment.description == REMEDIATION_MARKER:
        return error_response("Không tìm thấy kết quả làm bài.", status=404)

    if attempt.status == "in_progress":
        deadline = _attempt_deadline(attempt, assessment)
        if utcnow() >= deadline:
            _grade_and_finalize_attempt(attempt, assessment, now=deadline)
        elif attempt.user_id == g.current_user.id:
            return redirect(url_for("library.quiz_page", id=attempt.assessment_id))

    answers = db.session.scalars(
        select(AttemptAnswer)
        .where(AttemptAnswer.attempt_id == attempt.id)
        .order_by(AttemptAnswer.id.asc())
    ).all()
    answer_map = {ans.question_id: ans for ans in answers}
    aq_by_qid = {aq.question_id: aq for aq in assessment.assessment_questions}

    review_list = []
    unanswered_count = 0
    if answers:
        Question = get_model("Question")
        q_ids = [ans.question_id for ans in answers]
        questions = db.session.scalars(
            select(Question).options(selectinload(Question.options)).where(Question.id.in_(q_ids))
        ).all()
        question_map = {q.id: q for q in questions}
        ordered_answers = sorted(
            answers,
            key=lambda ans: (
                aq_by_qid[ans.question_id].order_num if ans.question_id in aq_by_qid else 10**9,
                ans.id,
            ),
        )
        for display_idx, user_ans in enumerate(ordered_answers, start=1):
            q = question_map.get(user_ans.question_id)
            if q is None:
                continue
            aq = aq_by_qid.get(q.id)
            selected_id = user_ans.selected_option_id
            is_ans_correct = bool(user_ans.is_correct)
            is_unanswered = selected_id is None
            if is_unanswered:
                unanswered_count += 1
            correct_option = next((opt for opt in q.options if opt.is_correct), None)
            selected_option = next((opt for opt in q.options if opt.id == selected_id), None)

            review_list.append(
                {
                    "order_num": aq.order_num if aq is not None else display_idx,
                    "question": q,
                    "options": list(q.options),
                    "points": aq.points if aq is not None else 1.0,
                    "selected_option_id": selected_id,
                    "selected_option": selected_option,
                    "correct_option": correct_option,
                    "is_correct": is_ans_correct,
                    "is_unanswered": is_unanswered,
                    "is_retired": (not q.is_active) or (aq is None),
                    "explanation": q.explanation,
                }
            )
    elif (attempt.total_questions or 0) > 0:
        aqs = _assessment_active_questions(assessment)
        for aq in aqs:
            q = aq.question
            user_ans = answer_map.get(q.id)
            selected_id = user_ans.selected_option_id if user_ans else None
            is_ans_correct = bool(user_ans.is_correct) if user_ans else False
            is_unanswered = selected_id is None
            if is_unanswered:
                unanswered_count += 1
            correct_option = next((opt for opt in q.options if opt.is_correct), None)
            selected_option = next((opt for opt in q.options if opt.id == selected_id), None)

            review_list.append(
                {
                    "order_num": aq.order_num,
                    "question": q,
                    "options": list(q.options),
                    "points": aq.points,
                    "selected_option_id": selected_id,
                    "selected_option": selected_option,
                    "correct_option": correct_option,
                    "is_correct": is_ans_correct,
                    "is_unanswered": is_unanswered,
                    "is_retired": False,
                    "explanation": q.explanation,
                }
            )

    wrong_count = max(0, len(review_list) - (attempt.correct_answers or 0) - unanswered_count)
    elapsed_seconds = None
    if attempt.start_time and attempt.submit_time:
        elapsed_seconds = max(
            0, int((_ensure_utc(attempt.submit_time) - _ensure_utc(attempt.start_time)).total_seconds())
        )

    is_passed = (attempt.score or 0.0) >= assessment.pass_score
    attempt_user = db.session.get(User, attempt.user_id) or g.current_user
    recommendations = analyze_attempt_recommendations(attempt, assessment)
    is_adaptive = assessment.description == ADAPTIVE_MARKER
    assessment_resources = (
        {}
        if is_adaptive
        else get_assessment_links_batch([assessment.id], active_only=True).get(assessment.id, {})
    )

    return render_template(
        "results.html",
        assessment=assessment,
        attempt=attempt,
        attempt_user=attempt_user,
        is_staff_view=(attempt.user_id != g.current_user.id),
        is_passed=is_passed,
        is_adaptive=is_adaptive,
        review_list=review_list,
        unanswered_count=unanswered_count,
        wrong_count=wrong_count,
        elapsed_seconds=elapsed_seconds,
        auto_submitted=(request.args.get("auto_submitted") == "1"),
        recommendations=recommendations,
        assessment_resources=assessment_resources,
        user=g.current_user,
    )


@library_bp.get("/api/attempts/<int:attempt_id>/recommendations")
@login_required
def attempt_recommendations(attempt_id):
    try:
        Attempt = get_model("Attempt")
        Assessment = get_model("Assessment")
    except RuntimeError as exc:
        return error_response(str(exc), status=503)

    attempt = db.session.get(Attempt, attempt_id)
    is_staff = g.current_user.role in {"admin", "teacher"}
    if attempt is None or (attempt.user_id != g.current_user.id and not is_staff):
        return error_response("Không tìm thấy kết quả làm bài.", status=404)

    assessment = db.session.get(Assessment, attempt.assessment_id)
    if assessment is None:
        return error_response("Không tìm thấy đề thi tương ứng.", status=404)
    if assessment.description == REMEDIATION_MARKER and attempt.user_id == g.current_user.id:
        rem_sess = getattr(attempt, "remediation_session", None)
        if rem_sess is not None:
            return redirect(url_for("notebook.remediation_page", session_id=rem_sess.id))
        return error_response("Phiên ôn tập sổ tay không dùng trang kết quả đề thi thường.", status=400)
    if assessment.description == REMEDIATION_MARKER:
        return error_response("Không tìm thấy kết quả làm bài.", status=404)

    if attempt.status == "in_progress":
        deadline = _attempt_deadline(attempt, assessment)
        if utcnow() >= deadline:
            _grade_and_finalize_attempt(attempt, assessment, now=deadline)
        else:
            return error_response("Bài làm chưa kết thúc.", status=400)

    return success_response(analyze_attempt_recommendations(attempt, assessment))


@library_bp.get("/api/recommendations")
@login_required
def latest_recommendations():
    try:
        Attempt = get_model("Attempt")
        Assessment = get_model("Assessment")
    except RuntimeError as exc:
        return error_response(str(exc), status=503)

    stmt = (
        select(Attempt)
        .join(Assessment, Assessment.id == Attempt.assessment_id)
        .where(
            Attempt.user_id == g.current_user.id,
            Attempt.status == "completed",
            not_remediation_assessment_expr(Assessment),
        )
    )
    subject_id = request.args.get("subject_id")
    if subject_id:
        try:
            stmt = stmt.where(Assessment.subject_id == _as_int(subject_id, "subject_id"))
        except ValueError as exc:
            return error_response(str(exc), status=400)

    latest = db.session.scalar(
        stmt.order_by(Attempt.submit_time.desc(), Attempt.id.desc()).limit(1)
    )
    if latest is None:
        return success_response(
            {
                "has_attempts": False,
                "message": "Hãy hoàn thành ít nhất một bài kiểm tra hoặc luyện tập để nhận gợi ý ôn tập cá nhân hóa.",
                "recommended_materials": [],
                "recommended_assessments": [],
                "adaptive_suggestions": [],
                "weak_topics": [],
            }
        )

    assessment = db.session.get(Assessment, latest.assessment_id)
    payload = analyze_attempt_recommendations(latest, assessment)
    payload["has_attempts"] = True
    payload["attempt_id"] = latest.id
    payload["assessment_title"] = assessment.title if assessment else ""
    return success_response(payload)


def _serialize_practice_question(question):
    return {
        "id": question.id,
        "topic": question.topic,
        "content": question.content,
        "difficulty": float(question.difficulty),
        "options": [{"id": opt.id, "content": opt.content} for opt in question.options],
    }


@library_bp.get("/api/practice/profile")
@login_required
def practice_profile():
    try:
        Subject = get_model("Subject")
        Lesson = get_model("Lesson")
        Question = get_model("Question")
        QuestionLesson = get_model("QuestionLesson")
        subject_id = _as_int(request.args.get("subject_id"), "subject_id")
    except ValueError as exc:
        return error_response(str(exc), status=400)
    except RuntimeError as exc:
        return error_response(str(exc), status=503)

    subject = db.session.get(Subject, subject_id)
    if subject is None or not subject.is_active:
        return error_response("Không tìm thấy môn học.", status=404)

    lesson_id = None
    if request.args.get("lesson_id"):
        try:
            lesson_id = _as_int(request.args.get("lesson_id"), "lesson_id")
        except ValueError as exc:
            return error_response(str(exc), status=400)
    topic = (request.args.get("topic") or "").strip() or None

    level_info = estimate_user_level(g.current_user.id, subject.id, lesson_id=lesson_id, topic=topic)

    q_rows = db.session.scalars(
        select(Question)
        .options(selectinload(Question.options))
        .where(Question.subject_id == subject.id, Question.is_active.is_(True))
    ).all()
    usable_qs = [
        q
        for q in q_rows
        if len(q.options) == 4 and sum(1 for o in q.options if o.is_correct) == 1
    ]
    topic_counts = {}
    for q in usable_qs:
        t = (q.topic or "").strip()
        if t:
            topic_counts[t] = topic_counts.get(t, 0) + 1

    q_filtered = usable_qs
    if lesson_id is not None:
        linked_qids = set(
            db.session.scalars(
                select(QuestionLesson.question_id).where(QuestionLesson.lesson_id == lesson_id)
            ).all()
        )
        q_filtered = [q for q in q_filtered if q.id in linked_qids]
    if topic:
        q_filtered = [q for q in q_filtered if (q.topic or "").strip() == topic]

    lessons = db.session.scalars(
        select(Lesson)
        .where(Lesson.subject_id == subject.id, Lesson.status == "published")
        .order_by(Lesson.order_num.asc(), Lesson.id.asc())
    ).all()

    return success_response(
        {
            "subject_id": subject.id,
            "subject_name": subject.name,
            "level": level_info["level"],
            "tier": level_info["tier"],
            "answered_count": level_info["answered_count"],
            "available_questions": len(q_filtered),
            "topics": [
                {"topic": t, "count": topic_counts[t]} for t in sorted(topic_counts)
            ],
            "lessons": [
                {"id": l.id, "code": l.code, "title": l.title} for l in lessons
            ],
        }
    )


@library_bp.post("/api/practice/start")
@login_required
def start_adaptive_practice():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return error_response("Request body phải là JSON.", status=400)

    try:
        Subject = get_model("Subject")
        Lesson = get_model("Lesson")
        Attempt = get_model("Attempt")
        AttemptAnswer = get_model("AttemptAnswer")
        subject_id = _as_int(body.get("subject_id"), "subject_id")
    except ValueError as exc:
        return error_response(str(exc), status=400)
    except RuntimeError as exc:
        return error_response(str(exc), status=503)

    subject = db.session.get(Subject, subject_id)
    if subject is None or not subject.is_active:
        return error_response("Không tìm thấy môn học.", status=404)

    lesson_id = None
    if body.get("lesson_id"):
        try:
            lesson_id = _as_int(body.get("lesson_id"), "lesson_id")
        except ValueError as exc:
            return error_response(str(exc), status=400)
        lesson = db.session.get(Lesson, lesson_id)
        if lesson is None or lesson.subject_id != subject.id or lesson.status != "published":
            return error_response("Không tìm thấy bài học phù hợp.", status=404)

    topic = str(body.get("topic") or "").strip() or None
    try:
        target_count = int(body.get("target_count", 10))
    except (TypeError, ValueError):
        return error_response("target_count phải là số nguyên.", status=400)
    target_count = max(1, min(30, target_count))

    level_info = estimate_user_level(
        g.current_user.id, subject.id, lesson_id=lesson_id, topic=topic
    )
    first_q, fallback_used = select_next_adaptive_question(
        subject.id, level_info["level"], excluded_ids=set(), lesson_id=lesson_id, topic=topic
    )
    if first_q is None:
        return error_response(
            "Hiện chưa có câu hỏi phù hợp cho môn học/chủ đề đã chọn.", status=404
        )

    container = get_or_create_adaptive_assessment(subject)
    attempt = Attempt(
        user_id=g.current_user.id,
        assessment_id=container.id,
        total_questions=1,
        correct_answers=0,
        score=None,
        start_time=utcnow(),
        status="in_progress",
    )
    db.session.add(attempt)
    db.session.flush()
    db.session.add(
        AttemptAnswer(
            attempt_id=attempt.id,
            question_id=first_q.id,
            selected_option_id=None,
            is_correct=None,
        )
    )
    db.session.commit()

    session[f"adaptive_{attempt.id}"] = {
        "subject_id": subject.id,
        "lesson_id": lesson_id,
        "topic": topic,
        "target_count": target_count,
        "current_level": level_info["level"],
        "initial_level": level_info["level"],
    }
    session.modified = True

    return success_response(
        {
            "attempt_id": attempt.id,
            "subject_id": subject.id,
            "subject_name": subject.name,
            "lesson_id": lesson_id,
            "topic": topic,
            "target_count": target_count,
            "question_number": 1,
            "current_level": level_info["level"],
            "level_tier": level_info["tier"],
            "fallback_used": fallback_used,
            "question": _serialize_practice_question(first_q),
        },
        "Đã bắt đầu phiên luyện tập thích ứng.",
        status=201,
    )


@library_bp.post("/api/practice/<int:attempt_id>/answer")
@login_required
def answer_adaptive_question(attempt_id):
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return error_response("Request body phải là JSON.", status=400)

    try:
        Attempt = get_model("Attempt")
        Assessment = get_model("Assessment")
        AttemptAnswer = get_model("AttemptAnswer")
        Question = get_model("Question")
        qid = _as_int(body.get("question_id"), "question_id")
        selected_opt_id = _as_int(body.get("selected_option_id"), "selected_option_id")
    except ValueError as exc:
        return error_response(str(exc), status=400)
    except RuntimeError as exc:
        return error_response(str(exc), status=503)

    attempt = db.session.get(Attempt, attempt_id)
    if attempt is None or attempt.user_id != g.current_user.id:
        return error_response("Không tìm thấy phiên luyện tập.", status=404)

    assessment = db.session.get(Assessment, attempt.assessment_id)
    if assessment is None or assessment.description != ADAPTIVE_MARKER:
        return error_response("Phiên này không phải chế độ luyện tập thích ứng.", status=400)

    if attempt.status != "in_progress":
        return error_response(
            "Phiên luyện tập đã kết thúc.",
            status=409,
            data={"results_url": url_for("library.quiz_results", attempt_id=attempt.id)},
        )

    ans_row = db.session.scalar(
        select(AttemptAnswer).where(
            AttemptAnswer.attempt_id == attempt.id, AttemptAnswer.question_id == qid
        )
    )
    if ans_row is None:
        return error_response("Câu hỏi này không thuộc câu hiện tại của phiên luyện tập.", status=400)
    if ans_row.is_correct is not None:
        return error_response("Câu hỏi này đã được trả lời.", status=409)

    question = db.session.scalar(
        select(Question).options(selectinload(Question.options)).where(Question.id == qid)
    )
    if question is None:
        return error_response("Không tìm thấy câu hỏi.", status=404)

    matching_opt = next((o for o in question.options if o.id == selected_opt_id), None)
    if matching_opt is None:
        return error_response("Đáp án không thuộc câu hỏi này.", status=400)

    is_correct = bool(matching_opt.is_correct)
    correct_opt = next((o for o in question.options if o.is_correct), None)
    ans_row.selected_option_id = matching_opt.id
    ans_row.is_correct = is_correct
    if is_correct:
        attempt.correct_answers = (attempt.correct_answers or 0) + 1
    db.session.flush()

    meta_key = f"adaptive_{attempt.id}"
    meta = session.get(meta_key)
    if not isinstance(meta, dict):
        est = estimate_user_level(g.current_user.id, assessment.subject_id)
        meta = {
            "subject_id": assessment.subject_id,
            "lesson_id": None,
            "topic": None,
            "target_count": 10,
            "current_level": est["level"],
        }

    prev_level = float(meta.get("current_level", 5.0))
    new_level = update_adaptive_level(prev_level, float(question.difficulty), is_correct)
    meta["current_level"] = new_level
    session[meta_key] = meta
    session.modified = True

    all_answers = db.session.scalars(
        select(AttemptAnswer).where(AttemptAnswer.attempt_id == attempt.id)
    ).all()
    answered_count = sum(1 for a in all_answers if a.is_correct is not None)
    excluded_ids = {a.question_id for a in all_answers}
    target_count = int(meta.get("target_count", 10))

    feedback = {
        "question_id": question.id,
        "is_correct": is_correct,
        "correct_option_id": correct_opt.id if correct_opt else None,
        "explanation": question.explanation,
        "previous_level": prev_level,
        "new_level": new_level,
        "level_delta": round(new_level - prev_level, 2),
        "level_tier": level_tier_label(new_level),
        "answered_count": answered_count,
        "correct_answers": attempt.correct_answers,
    }

    def _finalize_practice(reason_code, message_text):
        now = utcnow()
        start_utc = _ensure_utc(attempt.start_time)
        attempt.total_questions = answered_count
        attempt.score = (
            round((attempt.correct_answers / answered_count) * 100, 1)
            if answered_count > 0
            else 0.0
        )
        attempt.status = "completed"
        attempt.submit_time = now if now >= start_utc else start_utc
        db.session.flush()
        apply_attempt_progress(attempt.id, commit=False)
        db.session.commit()
        return success_response(
            {
                **feedback,
                "session_completed": True,
                "completion_reason": reason_code,
                "results_url": url_for("library.quiz_results", attempt_id=attempt.id),
            },
            message_text,
        )

    if answered_count >= target_count:
        return _finalize_practice(
            "target_reached", "Bạn đã hoàn thành đủ số câu mục tiêu!"
        )

    next_q, fallback_used = select_next_adaptive_question(
        meta.get("subject_id", assessment.subject_id),
        new_level,
        excluded_ids=excluded_ids,
        lesson_id=meta.get("lesson_id"),
        topic=meta.get("topic"),
    )
    if next_q is None:
        return _finalize_practice(
            "pool_exhausted",
            "Đã hoàn thành toàn bộ câu hỏi phù hợp còn lại trong chủ đề này!",
        )

    db.session.add(
        AttemptAnswer(
            attempt_id=attempt.id,
            question_id=next_q.id,
            selected_option_id=None,
            is_correct=None,
        )
    )
    attempt.total_questions = answered_count + 1
    db.session.commit()

    return success_response(
        {
            **feedback,
            "session_completed": False,
            "question_number": answered_count + 1,
            "target_count": target_count,
            "fallback_used": fallback_used,
            "next_question": _serialize_practice_question(next_q),
        }
    )


@library_bp.post("/api/practice/<int:attempt_id>/finish")
@login_required
def finish_adaptive_practice(attempt_id):
    try:
        Attempt = get_model("Attempt")
        Assessment = get_model("Assessment")
        AttemptAnswer = get_model("AttemptAnswer")
    except RuntimeError as exc:
        return error_response(str(exc), status=503)

    attempt = db.session.get(Attempt, attempt_id)
    if attempt is None or attempt.user_id != g.current_user.id:
        return error_response("Không tìm thấy phiên luyện tập.", status=404)

    assessment = db.session.get(Assessment, attempt.assessment_id)
    if assessment is None or assessment.description != ADAPTIVE_MARKER:
        return error_response("Phiên này không phải chế độ luyện tập thích ứng.", status=400)

    if attempt.status == "completed":
        return success_response(
            {
                "session_completed": True,
                "results_url": url_for("library.quiz_results", attempt_id=attempt.id),
            }
        )

    db.session.execute(
        delete(AttemptAnswer).where(
            AttemptAnswer.attempt_id == attempt.id, AttemptAnswer.is_correct.is_(None)
        )
    )
    db.session.flush()

    graded = db.session.scalars(
        select(AttemptAnswer).where(AttemptAnswer.attempt_id == attempt.id)
    ).all()
    answered_count = len(graded)
    correct_count = sum(1 for a in graded if a.is_correct)
    now = utcnow()
    start_utc = _ensure_utc(attempt.start_time)

    if answered_count == 0:
        attempt.total_questions = 0
        attempt.correct_answers = 0
        attempt.status = "abandoned"
        attempt.submit_time = now if now >= start_utc else start_utc
        db.session.commit()
        return success_response(
            {"abandoned": True, "redirect_url": url_for("library.practice_page")},
            "Đã hủy phiên luyện tập chưa có câu trả lời.",
        )

    attempt.total_questions = answered_count
    attempt.correct_answers = correct_count
    attempt.score = round((correct_count / answered_count) * 100, 1)
    attempt.status = "completed"
    attempt.submit_time = now if now >= start_utc else start_utc
    db.session.flush()
    apply_attempt_progress(attempt.id, commit=False)
    db.session.commit()

    return success_response(
        {
            "session_completed": True,
            "score": attempt.score,
            "correct_answers": correct_count,
            "total_questions": answered_count,
            "results_url": url_for("library.quiz_results", attempt_id=attempt.id),
        },
        "Đã hoàn thành phiên luyện tập thích ứng.",
    )


@library_bp.get("/api/attempts/summary")
@login_required
def my_attempts_summary():
    try:
        Attempt = get_model("Attempt")
        Assessment = get_model("Assessment")
    except RuntimeError as exc:
        return error_response(str(exc), status=503)

    _finalize_expired_user_attempts(g.current_user.id)

    rows = db.session.execute(
        select(Attempt, Assessment)
        .join(Assessment, Assessment.id == Attempt.assessment_id)
        .where(
            Attempt.user_id == g.current_user.id,
            not_remediation_assessment_expr(Assessment),
        )
    ).all()

    total_attempts = len(rows)
    completed = [(a, assess) for a, assess in rows if a.status == "completed"]
    in_progress = sum(1 for a, _ in rows if a.status == "in_progress")
    scores = [float(a.score) for a, _ in completed if a.score is not None]
    average_score = round(sum(scores) / len(scores), 1) if scores else 0.0
    best_score = round(max(scores), 1) if scores else 0.0
    passed_count = sum(
        1 for a, assess in completed if a.score is not None and a.score >= assess.pass_score
    )
    pass_rate = round((passed_count / len(completed)) * 100, 1) if completed else 0.0

    return success_response(
        {
            "total_attempts": total_attempts,
            "completed_attempts": len(completed),
            "in_progress_attempts": in_progress,
            "average_score": average_score,
            "best_score": best_score,
            "passed_count": passed_count,
            "pass_rate": pass_rate,
        }
    )


@library_bp.get("/api/attempts")
@login_required
def list_my_attempts():
    try:
        Attempt = get_model("Attempt")
        Assessment = get_model("Assessment")
        Subject = get_model("Subject")
        _finalize_expired_user_attempts(g.current_user.id)
        page, limit = get_page_args()

        stmt = (
            select(Attempt)
            .join(Assessment, Assessment.id == Attempt.assessment_id)
            .join(Subject, Subject.id == Assessment.subject_id)
            .where(
                Attempt.user_id == g.current_user.id,
                not_remediation_assessment_expr(Assessment),
            )
        )

        subject_id = request.args.get("subject_id")
        if subject_id:
            stmt = stmt.where(Assessment.subject_id == _as_int(subject_id, "subject_id"))

        assessment_id = request.args.get("assessment_id")
        if assessment_id:
            stmt = stmt.where(Attempt.assessment_id == _as_int(assessment_id, "assessment_id"))

        status = request.args.get("status", "").strip().lower()
        if status:
            if status not in {"in_progress", "completed", "abandoned"}:
                return error_response("status không hợp lệ.", status=400)
            stmt = stmt.where(Attempt.status == status)

        stmt = stmt.order_by(Attempt.start_time.desc(), Attempt.id.desc())
        result = db.paginate(stmt, page=page, per_page=limit, error_out=False)

        assess_ids = {att.assessment_id for att in result.items}
        assess_map = (
            {
                a.id: a
                for a in db.session.scalars(
                    select(Assessment)
                    .options(selectinload(Assessment.subject))
                    .where(Assessment.id.in_(assess_ids))
                ).all()
            }
            if assess_ids
            else {}
        )

        now = utcnow()
        data = []
        for att in result.items:
            assess = assess_map.get(att.assessment_id)
            subj = assess.subject if assess else None
            if assess is None or subj is None:
                continue
            score_val = float(att.score) if att.score is not None else None
            is_passed = (
                score_val is not None
                and att.status == "completed"
                and score_val >= assess.pass_score
            )
            duration_seconds = None
            if att.start_time and att.submit_time:
                duration_seconds = max(
                    0,
                    int((_ensure_utc(att.submit_time) - _ensure_utc(att.start_time)).total_seconds()),
                )
            remaining_seconds = None
            if att.status == "in_progress":
                remaining_seconds = max(0, int((_attempt_deadline(att, assess) - now).total_seconds()))

            data.append(
                {
                    "id": att.id,
                    "assessment_id": assess.id,
                    "assessment_title": assess.title,
                    "assessment_type": assess.type,
                    "subject_id": subj.id,
                    "subject_name": subj.name,
                    "score": score_val,
                    "pass_score": assess.pass_score,
                    "is_passed": is_passed,
                    "correct_answers": att.correct_answers,
                    "total_questions": att.total_questions,
                    "status": att.status,
                    "start_time": att.start_time.isoformat() if att.start_time else None,
                    "submit_time": att.submit_time.isoformat() if att.submit_time else None,
                    "duration_seconds": duration_seconds,
                    "remaining_seconds": remaining_seconds,
                    "results_url": url_for("library.quiz_results", attempt_id=att.id),
                    "quiz_url": url_for("library.quiz_page", id=assess.id),
                }
            )
    except ValueError as exc:
        return error_response(str(exc), status=400)
    except RuntimeError as exc:
        return error_response(str(exc), status=503)

    return success_response(data, pagination=pagination_data(result))


def _as_int(value, field_name):
    try:
        return int(value)
    except (TypeError, ValueError):
        raise ValueError("{} phải là số nguyên.".format(field_name)) from None


def _material_data(material):
    subject = getattr(material, "subject", None)
    from app.models.hierarchy import Lesson, LessonMaterial

    lms = db.session.scalars(
        select(Lesson)
        .join(LessonMaterial, LessonMaterial.lesson_id == Lesson.id)
        .where(LessonMaterial.material_id == material.id)
        .order_by(Lesson.order_num)
    ).all()

    if material.title and material.title.strip():
        display_title = material.title.strip()
    elif lms:
        if len(lms) == 1:
            display_title = f"{lms[0].code}: {lms[0].title}"
        else:
            codes = " & ".join(
                l.code.split("-")[-1] if idx > 0 else l.code for idx, l in enumerate(lms)
            )
            titles = " & ".join(l.title for l in lms)
            display_title = f"{codes}: {titles}"
    else:
        display_title = "Tài liệu"

    lesson_code = (
        (
            lms[0].code
            if len(lms) == 1
            else " & ".join(
                l.code.split("-")[-1] if idx > 0 else l.code for idx, l in enumerate(lms)
            )
        )
        if lms
        else None
    )

    lesson_title = (
        (lms[0].title if len(lms) == 1 else " & ".join(l.title for l in lms)) if lms else None
    )

    return {
        "id": material.id,
        "subject_id": material.subject_id,
        "subject_name": getattr(subject, "name", None),
        "lesson_code": lesson_code,
        "lesson_title": lesson_title,
        "title": display_title,
        "description": material.description,
        "file_url": material.file_url,
        "storage_bucket": material.storage_bucket,
        "storage_path": material.storage_path,
        "file_endpoint": url_for("library.material_file", material_id=material.id),
        "difficulty": float(material.difficulty),
        "is_active": material.is_active,
    }


def _assessment_data(assessment, question_count, author_name=None, links_info=None):
    subject = getattr(assessment, "subject", None)
    links = links_info or {}
    return {
        "id": assessment.id,
        "subject_id": assessment.subject_id,
        "subject_name": getattr(subject, "name", None),
        "title": assessment.title,
        "description": assessment.description,
        "type": assessment.type,
        "duration_minutes": assessment.duration_minutes,
        "pass_score": assessment.pass_score,
        "question_count": question_count,
        "author_name": author_name or "Giảng viên VISE",
        "topic": links.get("topic"),
        "lessons": links.get("lessons", []),
        "materials": links.get("materials", []),
        "related_topics": links.get("related_topics", []),
    }


def _escape_like(value):
    return value.replace("!", "!!").replace("%", "!%").replace("_", "!_")


def _unaccent_contains(column, search):
    escaped = _escape_like(search)
    return func.unaccent(column).ilike(func.unaccent(f"%{escaped}%"), escape="!")


def _materials_response(favorites_of_user_id=None):
    """Shared by GET /api/materials and GET /api/favorites/materials.

    When favorites_of_user_id is set, only that user's favorite materials are listed.
    """
    try:
        Material = get_model("Material")
        Subject = get_model("Subject")
        FavoriteMaterial = get_model("FavoriteMaterial")
        page, limit = get_page_args()
        stmt = (
            select(Material)
            .join(Subject, Subject.id == Material.subject_id)
            .where(Material.is_active.is_(True), Subject.is_active.is_(True))
        )

        if favorites_of_user_id is not None:
            stmt = stmt.where(
                Material.id.in_(
                    select(FavoriteMaterial.material_id).where(
                        FavoriteMaterial.user_id == favorites_of_user_id
                    )
                )
            )

        search = request.args.get("search", "").strip()
        if search:
            stmt = stmt.where(_unaccent_contains(Material.title, search))

        subject_id = request.args.get("subject_id")
        if subject_id:
            stmt = stmt.where(Material.subject_id == _as_int(subject_id, "subject_id"))

        lesson_id = request.args.get("lesson_id")
        if lesson_id:
            from app.models.hierarchy import LessonMaterial

            lid = _as_int(lesson_id, "lesson_id")
            stmt = stmt.where(
                Material.id.in_(
                    select(LessonMaterial.material_id).where(LessonMaterial.lesson_id == lid)
                )
            )

        difficulty = request.args.get("difficulty", "").strip().lower()
        if difficulty:
            stmt = stmt.where(Material.difficulty == parse_difficulty(difficulty))

        from app.models.hierarchy import Lesson, LessonMaterial

        stmt = (
            stmt.outerjoin(LessonMaterial, LessonMaterial.material_id == Material.id)
            .outerjoin(Lesson, Lesson.id == LessonMaterial.lesson_id)
            .group_by(Material.id)
            .order_by(func.min(func.coalesce(Lesson.order_num, 9999)).asc(), Material.id.asc())
        )
        result = db.paginate(stmt, page=page, per_page=limit, error_out=False)

        # Only students can favorite; one query covers every material on this page.
        favorite_ids = set()
        if favorites_of_user_id is not None:
            favorite_ids = {item.id for item in result.items}
        else:
            user = get_current_user()
            if user is not None and user.role == "student" and result.items:
                favorite_ids = set(
                    db.session.scalars(
                        select(FavoriteMaterial.material_id).where(
                            FavoriteMaterial.user_id == user.id,
                            FavoriteMaterial.material_id.in_([item.id for item in result.items]),
                        )
                    )
                )
    except ValueError as exc:
        return error_response(str(exc), status=400)
    except RuntimeError as exc:
        return error_response(str(exc), status=503)

    data = []
    for item in result.items:
        row = _material_data(item)
        row["is_favorite"] = item.id in favorite_ids
        data.append(row)
    return success_response(data, pagination=pagination_data(result))


@library_bp.get("/api/materials")
def list_materials():
    return _materials_response()


@library_bp.get("/api/materials/<int:material_id>")
def material_detail(material_id):
    try:
        Material = get_model("Material")
    except RuntimeError as exc:
        return error_response(str(exc), status=503)

    material = db.session.get(Material, material_id)
    if material is None or not material.is_active or not material.subject or not material.subject.is_active:
        return error_response("Không tìm thấy tài liệu.", status=404)
    return success_response(_material_data(material))


def _active_material_or_none(material_id):
    Material = get_model("Material")
    material = db.session.get(Material, material_id)
    if material is None or not material.is_active or not material.subject or not material.subject.is_active:
        return None
    return material


@library_bp.get("/api/favorites/materials")
@role_required(["student"])
def list_favorite_materials():
    return _materials_response(favorites_of_user_id=g.current_user.id)


@library_bp.post("/api/favorites/materials/<int:material_id>")
@role_required(["student"])
def add_favorite_material(material_id):
    try:
        FavoriteMaterial = get_model("FavoriteMaterial")
        material = _active_material_or_none(material_id)
    except RuntimeError as exc:
        return error_response(str(exc), status=503)
    if material is None:
        return error_response("Không tìm thấy tài liệu.", status=404)

    # ON CONFLICT DO NOTHING keeps repeated or concurrent requests idempotent.
    db.session.execute(
        pg_insert(FavoriteMaterial)
        .values(user_id=g.current_user.id, material_id=material.id)
        .on_conflict_do_nothing(constraint="uq_favorite_materials_user_material")
    )
    db.session.commit()
    return success_response(
        {"material_id": material.id, "is_favorite": True},
        "Đã thêm tài liệu vào danh sách yêu thích.",
    )


@library_bp.delete("/api/favorites/materials/<int:material_id>")
@role_required(["student"])
def remove_favorite_material(material_id):
    try:
        FavoriteMaterial = get_model("FavoriteMaterial")
    except RuntimeError as exc:
        return error_response(str(exc), status=503)

    db.session.execute(
        delete(FavoriteMaterial).where(
            FavoriteMaterial.user_id == g.current_user.id,
            FavoriteMaterial.material_id == material_id,
        )
    )
    db.session.commit()
    return success_response(
        {"material_id": material_id, "is_favorite": False},
        "Đã bỏ tài liệu khỏi danh sách yêu thích.",
    )


@library_bp.get("/api/assessments")
def list_assessments():
    try:
        Assessment = get_model("Assessment")
        AssessmentQuestion = get_model("AssessmentQuestion")
        LearningRule = get_model("LearningRule")
        Subject = get_model("Subject")
        User = get_model("User")
        page, limit = get_page_args()
        stmt = (
            select(Assessment)
            .join(Subject, Subject.id == Assessment.subject_id)
            .where(
                Assessment.is_active.is_(True),
                Subject.is_active.is_(True),
                or_(Assessment.description.is_(None), Assessment.description.notin_((ADAPTIVE_MARKER, REMEDIATION_MARKER))),
            )
        )

        search = request.args.get("search", "").strip()
        if search:
            stmt = stmt.where(
                or_(
                    _unaccent_contains(Assessment.title, search),
                    _unaccent_contains(func.coalesce(Assessment.description, ""), search),
                )
            )

        subject_id = request.args.get("subject_id")
        if subject_id:
            stmt = stmt.where(Assessment.subject_id == _as_int(subject_id, "subject_id"))

        lesson_id = request.args.get("lesson_id")
        if lesson_id:
            from app.models.hierarchy import QuestionLesson

            lid = _as_int(lesson_id, "lesson_id")
            explicit_rules = db.session.scalars(
                select(LearningRule).where(
                    LearningRule.trigger_condition.like(f"__assessment_lesson__:%:{lid}")
                )
            ).all()
            explicit_aids = []
            for r in explicit_rules:
                try:
                    explicit_aids.append(int(r.trigger_condition.split(":")[1]))
                except (IndexError, ValueError):
                    pass
            ql_subq = (
                select(AssessmentQuestion.assessment_id)
                .join(QuestionLesson, QuestionLesson.question_id == AssessmentQuestion.question_id)
                .where(QuestionLesson.lesson_id == lid)
            )
            if explicit_aids:
                stmt = stmt.where(
                    or_(Assessment.id.in_(explicit_aids), Assessment.id.in_(ql_subq))
                )
            else:
                stmt = stmt.where(Assessment.id.in_(ql_subq))

        assessment_type = request.args.get("type", "").strip().lower()
        if assessment_type:
            if assessment_type not in {"quiz", "exam", "practice"}:
                return error_response("type không hợp lệ.", status=400)
            stmt = stmt.where(Assessment.type == assessment_type)

        stmt = stmt.order_by(Assessment.id.asc())
        result = db.paginate(stmt, page=page, per_page=limit, error_out=False)
        creator_ids = {a.created_by for a in result.items if a.created_by is not None}
        author_map = (
            {
                u.id: u.full_name
                for u in db.session.scalars(select(User).where(User.id.in_(creator_ids))).all()
            }
            if creator_ids
            else {}
        )
        links_batch = get_assessment_links_batch([a.id for a in result.items], active_only=True)
        data = []
        for assessment in result.items:
            count = db.session.scalar(
                select(func.count(AssessmentQuestion.id)).where(
                    AssessmentQuestion.assessment_id == assessment.id
                )
            )
            data.append(
                _assessment_data(
                    assessment,
                    count or 0,
                    author_map.get(assessment.created_by),
                    links_batch.get(assessment.id),
                )
            )
    except ValueError as exc:
        return error_response(str(exc), status=400)
    except RuntimeError as exc:
        return error_response(str(exc), status=503)

    return success_response(data, pagination=pagination_data(result))


@library_bp.get("/api/assessments/<int:assessment_id>")
def assessment_detail(assessment_id):
    try:
        Assessment = get_model("Assessment")
        AssessmentQuestion = get_model("AssessmentQuestion")
        User = get_model("User")
    except RuntimeError as exc:
        return error_response(str(exc), status=503)

    assessment = db.session.get(Assessment, assessment_id)
    if assessment is None or not assessment.is_active or not assessment.subject or not assessment.subject.is_active:
        return error_response("Không tìm thấy đề thi.", status=404)

    question_count = db.session.scalar(
        select(func.count(AssessmentQuestion.id)).where(
            AssessmentQuestion.assessment_id == assessment.id
        )
    )
    author = db.session.get(User, assessment.created_by) if assessment.created_by else None
    links = get_assessment_links_batch([assessment.id], active_only=True).get(assessment.id, {})
    # Public detail deliberately excludes question text and correct answers.
    return success_response(
        _assessment_data(assessment, question_count or 0, author.full_name if author else None, links)
    )


@library_bp.get("/api/assessments/<int:assessment_id>/resources")
@login_required
def assessment_resources(assessment_id):
    try:
        Assessment = get_model("Assessment")
    except RuntimeError as exc:
        return error_response(str(exc), status=503)

    assessment = db.session.get(Assessment, assessment_id)
    if (
        assessment is None
        or not assessment.is_active
        or not assessment.subject
        or not assessment.subject.is_active
        or assessment.description == ADAPTIVE_MARKER
    ):
        return error_response("Không tìm thấy đề thi.", status=404)

    links = get_assessment_links_batch([assessment.id], active_only=True).get(assessment.id, {})
    return success_response(
        {
            "assessment_id": assessment.id,
            "subject_id": assessment.subject_id,
            "subject_name": assessment.subject.name,
            "topic": links.get("topic"),
            "lessons": links.get("lessons", []),
            "materials": links.get("materials", []),
            "related_topics": links.get("related_topics", []),
        }
    )
