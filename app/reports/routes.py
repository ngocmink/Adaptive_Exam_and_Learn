"""Báo lỗi câu hỏi: learners report faulty questions, staff review and respond."""
from flask import Blueprint, g, render_template, request
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import selectinload

from app.common.decorators import login_required, role_required
from app.common.pagination import positive_int
from app.common.responses import error_response, success_response
from app.extensions import db
from app.models import Attempt, AttemptAnswer, Question, QuestionReport, Subject
from app.models.question_report import REPORT_CATEGORIES, REPORT_STATUSES
from app.models.schema import utcnow

reports_bp = Blueprint("reports", __name__)

STAFF_ROLES = ["admin", "teacher"]
MAX_DESCRIPTION = 1000
CATEGORY_LABELS = {
    "wrong_answer": "Sai đáp án",
    "unclear": "Đề không rõ ràng",
    "display_error": "Lỗi hiển thị",
    "other": "Khác",
}
STATUS_LABELS = {"pending": "Chờ xử lý", "resolved": "Đã sửa", "rejected": "Từ chối"}


def _iso(dt):
    return dt.isoformat() if dt is not None else None


def _json_body():
    body = request.get_json(silent=True)
    return body if isinstance(body, dict) else None


def _serialize(report, *, staff=False, pending_counts=None):
    q = report.question
    data = {
        "id": report.id,
        "question_id": q.id,
        "question_content": q.content,
        "question_active": bool(q.is_active),
        "subject": {"id": q.subject.id, "code": q.subject.code, "name": q.subject.name},
        "topic": q.topic,
        "category": report.category,
        "category_label": CATEGORY_LABELS.get(report.category, report.category),
        "description": report.description,
        "status": report.status,
        "status_label": STATUS_LABELS.get(report.status, report.status),
        "staff_response": report.staff_response,
        "created_at": _iso(report.created_at),
        "handled_at": _iso(report.handled_at),
    }
    if staff:
        data.update(
            {
                "reporter": {"id": report.reporter.id, "full_name": report.reporter.full_name},
                "handled_by": report.handler.full_name if report.handler else None,
                "attempt_id": report.attempt_id,
                "difficulty": float(q.difficulty),
                "explanation": q.explanation,
                "options": [
                    {"id": o.id, "content": o.content, "is_correct": bool(o.is_correct)} for o in q.options
                ],
                "pending_reports_for_question": (pending_counts or {}).get(q.id, 0),
            }
        )
    return data


def _has_answered(user_id, question_id):
    """R6: learners may only report questions they actually answered (graded or in a submitted attempt)."""
    return db.session.scalar(
        select(func.count(AttemptAnswer.id))
        .join(Attempt, Attempt.id == AttemptAnswer.attempt_id)
        .where(
            Attempt.user_id == user_id,
            AttemptAnswer.question_id == question_id,
            or_(Attempt.status == "completed", AttemptAnswer.is_correct.is_not(None)),
        )
    ) > 0


def _paginate(stmt, serialize):
    page = positive_int("page", 1)
    limit = positive_int("limit", 10, 100)
    result = db.paginate(stmt, page=page, per_page=limit, error_out=False)
    return success_response(
        [serialize(item) for item in result.items],
        pagination={
            "page": page,
            "limit": limit,
            "total_records": result.total,
            "total_pages": result.pages,
        },
    )


# ---------------------------------------------------------------- learners

@reports_bp.get("/reports")
@login_required
def my_reports_page():
    return render_template("reports.html", user=g.current_user)


@reports_bp.post("/api/questions/<int:question_id>/reports")
@login_required
def create_report(question_id):
    body = _json_body()
    if body is None:
        return error_response("Request body phải là JSON.", status=400)

    category = str(body.get("category") or "").strip()
    if category not in REPORT_CATEGORIES:
        return error_response("Vui lòng chọn loại lỗi hợp lệ.", status=400)
    description = str(body.get("description") or "").strip() or None
    if description and len(description) > MAX_DESCRIPTION:
        return error_response(f"Mô tả tối đa {MAX_DESCRIPTION} ký tự.", status=400)
    if category == "other" and not description:
        return error_response("Vui lòng mô tả lỗi khi chọn loại “Khác”.", status=400)

    question = db.session.get(Question, question_id)
    if question is None or not _has_answered(g.current_user.id, question_id):
        return error_response("Bạn chỉ có thể báo lỗi câu hỏi mình đã làm.", status=404)

    attempt_id = body.get("attempt_id")
    if attempt_id is not None:
        try:
            attempt_id = int(attempt_id)
        except (TypeError, ValueError):
            return error_response("attempt_id phải là số nguyên.", status=400)
        attempt = db.session.get(Attempt, attempt_id)
        if attempt is None or attempt.user_id != g.current_user.id:
            attempt_id = None

    existing = db.session.scalar(
        select(QuestionReport).where(
            QuestionReport.user_id == g.current_user.id,
            QuestionReport.question_id == question_id,
            QuestionReport.status == "pending",
        )
    )
    if existing is not None:
        return error_response(
            "Bạn đã gửi báo lỗi cho câu này và đang chờ giáo viên xử lý.",
            status=409,
            data={"report_id": existing.id},
        )

    report = QuestionReport(
        question_id=question_id,
        user_id=g.current_user.id,
        attempt_id=attempt_id,
        category=category,
        description=description,
        status="pending",
    )
    db.session.add(report)
    try:
        db.session.commit()
    except IntegrityError:  # concurrent duplicate submit hits the partial unique index
        db.session.rollback()
        return error_response(
            "Bạn đã gửi báo lỗi cho câu này và đang chờ giáo viên xử lý.", status=409
        )
    return success_response(_serialize(report), "Đã gửi báo lỗi. Cảm ơn bạn!", status=201)


@reports_bp.get("/api/my/question-reports")
@login_required
def list_my_reports():
    status = (request.args.get("status") or "").strip()
    if status and status not in REPORT_STATUSES:
        return error_response("Trạng thái không hợp lệ.", status=400)
    stmt = (
        select(QuestionReport)
        .options(selectinload(QuestionReport.question).selectinload(Question.subject))
        .where(QuestionReport.user_id == g.current_user.id)
    )
    if status:
        stmt = stmt.where(QuestionReport.status == status)
    stmt = stmt.order_by(QuestionReport.created_at.desc(), QuestionReport.id.desc())
    return _paginate(stmt, _serialize)


# ---------------------------------------------------------------- staff

@reports_bp.get("/admin/question-reports")
@role_required(STAFF_ROLES)
def staff_reports_page():
    return render_template("admin_question_reports.html", user=g.current_user)


@reports_bp.get("/api/admin/question-reports")
@role_required(STAFF_ROLES)
def list_reports_for_staff():
    status = (request.args.get("status") or "pending").strip()
    if status not in REPORT_STATUSES + ("all",):
        return error_response("Trạng thái không hợp lệ.", status=400)
    category = (request.args.get("category") or "").strip()
    if category and category not in REPORT_CATEGORIES:
        return error_response("Loại lỗi không hợp lệ.", status=400)
    subject_id = positive_int("subject_id")

    pending_by_q = (
        select(QuestionReport.question_id, func.count(QuestionReport.id).label("cnt"))
        .where(QuestionReport.status == "pending")
        .group_by(QuestionReport.question_id)
        .subquery()
    )
    stmt = (
        select(QuestionReport)
        .join(Question, Question.id == QuestionReport.question_id)
        .outerjoin(pending_by_q, pending_by_q.c.question_id == QuestionReport.question_id)
        .options(
            selectinload(QuestionReport.question).selectinload(Question.subject),
            selectinload(QuestionReport.question).selectinload(Question.options),
            selectinload(QuestionReport.reporter),
            selectinload(QuestionReport.handler),
        )
    )
    if status != "all":
        stmt = stmt.where(QuestionReport.status == status)
    if category:
        stmt = stmt.where(QuestionReport.category == category)
    if subject_id is not None:
        stmt = stmt.where(Question.subject_id == subject_id)
    # Questions reported by many learners first, then oldest first so nothing waits forever.
    stmt = stmt.order_by(
        func.coalesce(pending_by_q.c.cnt, 0).desc(),
        QuestionReport.created_at.asc(),
        QuestionReport.id.asc(),
    )

    counts = dict(db.session.execute(select(pending_by_q.c.question_id, pending_by_q.c.cnt)).all())
    return _paginate(stmt, lambda r: _serialize(r, staff=True, pending_counts=counts))


@reports_bp.get("/api/admin/question-reports/summary")
@role_required(STAFF_ROLES)
def staff_reports_summary():
    rows = db.session.execute(
        select(QuestionReport.status, func.count(QuestionReport.id)).group_by(QuestionReport.status)
    ).all()
    by_status = {s: 0 for s in REPORT_STATUSES}
    by_status.update({s: c for s, c in rows})
    subjects = db.session.execute(
        select(Subject.id, Subject.code, Subject.name)
        .join(Question, Question.subject_id == Subject.id)
        .join(QuestionReport, QuestionReport.question_id == Question.id)
        .distinct()
        .order_by(Subject.code)
    ).all()
    return success_response(
        {
            "by_status": by_status,
            "subjects": [{"id": s.id, "code": s.code, "name": s.name} for s in subjects],
            "categories": [{"value": k, "label": v} for k, v in CATEGORY_LABELS.items()],
        }
    )


@reports_bp.patch("/api/admin/question-reports/<int:report_id>")
@role_required(STAFF_ROLES)
def handle_report(report_id):
    body = _json_body()
    if body is None:
        return error_response("Request body phải là JSON.", status=400)
    status = str(body.get("status") or "").strip()
    if status not in REPORT_STATUSES:
        return error_response("Trạng thái không hợp lệ.", status=400)
    response_text = str(body.get("staff_response") or "").strip() or None
    if response_text and len(response_text) > MAX_DESCRIPTION:
        return error_response(f"Phản hồi tối đa {MAX_DESCRIPTION} ký tự.", status=400)
    if status == "rejected" and not response_text:
        return error_response("Vui lòng ghi lý do khi từ chối báo lỗi.", status=400)

    report = db.session.get(QuestionReport, report_id)
    if report is None:
        return error_response("Không tìm thấy báo lỗi.", status=404)

    if status == "pending":
        clash = db.session.scalar(
            select(QuestionReport.id).where(
                QuestionReport.user_id == report.user_id,
                QuestionReport.question_id == report.question_id,
                QuestionReport.status == "pending",
                QuestionReport.id != report.id,
            )
        )
        if clash is not None:
            return error_response("Học viên đã có một báo lỗi khác đang chờ cho câu này.", status=409)

    report.status = status
    report.staff_response = response_text
    if status == "pending":
        report.handled_by = None
        report.handled_at = None
    else:
        report.handled_by = g.current_user.id
        report.handled_at = utcnow()

    resolve_siblings = bool(body.get("apply_to_all_pending")) and status != "pending"
    affected = 1
    if resolve_siblings:
        siblings = db.session.scalars(
            select(QuestionReport).where(
                QuestionReport.question_id == report.question_id,
                QuestionReport.status == "pending",
                QuestionReport.id != report.id,
            )
        ).all()
        for sib in siblings:
            sib.status = status
            sib.staff_response = response_text
            sib.handled_by = g.current_user.id
            sib.handled_at = report.handled_at
        affected += len(siblings)

    db.session.commit()
    pending_left = db.session.scalar(
        select(func.count(QuestionReport.id)).where(
            QuestionReport.question_id == report.question_id, QuestionReport.status == "pending"
        )
    )
    data = _serialize(report, staff=True, pending_counts={report.question_id: pending_left})
    data["affected"] = affected
    return success_response(data, f"Đã cập nhật {affected} báo lỗi.")
