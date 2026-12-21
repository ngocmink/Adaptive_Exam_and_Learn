"""HTTP routes (HTML pages + JSON APIs) for Smart Mistake Notebook & Adaptive Remediation."""
from flask import Blueprint, g, render_template, request, url_for

from app.common.decorators import login_required
from app.common.difficulty import parse_difficulty
from app.common.responses import error_response, success_response
from app.models import Attempt, MistakeProgress, Question, RemediationSession
from app.extensions import db
from app.notebook.constants import (
    VALID_SORTS,
    VALID_STATUSES,
    ensure_utc,
    now_utc,
)
from app.notebook.queries import (
    get_available_filters,
    get_mistake_detail,
    get_mistakes_summary,
    list_mistakes,
)
from app.notebook.remediation import (
    answer_remediation_question,
    finish_remediation_session,
    get_remediation_results,
    preview_remediation,
    serialize_session_state,
    start_remediation,
)
from app.notebook.review_service import save_note, set_manual_mastery
from app.notebook.serializers import (
    serialize_mistake_detail,
    serialize_mistake_list_item,
)

notebook_bp = Blueprint("notebook", __name__)


def _parse_optional_int(raw, name):
    if raw is None or str(raw).strip() == "":
        return None
    try:
        val = int(raw)
    except (TypeError, ValueError):
        raise ValueError(f"{name} phải là số nguyên.") from None
    if val < 1:
        raise ValueError(f"{name} phải lớn hơn 0.")
    return val


def _parse_bool(raw):
    if raw is None or str(raw).strip() == "":
        return False
    s = str(raw).strip().lower()
    if s in ("1", "true", "yes"):
        return True
    if s in ("0", "false", "no"):
        return False
    raise ValueError("Tham số boolean không hợp lệ.")


def _parse_filter_args():
    search = (request.args.get("search") or "").strip() or None
    subject_id = _parse_optional_int(request.args.get("subject_id"), "subject_id")
    lesson_id = _parse_optional_int(request.args.get("lesson_id"), "lesson_id")
    attempt_id = _parse_optional_int(request.args.get("attempt_id"), "attempt_id")

    difficulty = None
    raw_diff = (request.args.get("difficulty") or "").strip()
    if raw_diff:
        difficulty = parse_difficulty(raw_diff)

    status = (request.args.get("status") or "").strip().upper() or None
    if status is not None and status not in VALID_STATUSES:
        raise ValueError("status phải là NEW, REVIEWING hoặc MASTERED.")

    due_only = _parse_bool(request.args.get("due_only"))

    sort = (request.args.get("sort") or "recent").strip().lower()
    if sort not in VALID_SORTS:
        raise ValueError("sort không hợp lệ.")

    page = _parse_optional_int(request.args.get("page"), "page") or 1
    per_page = _parse_optional_int(request.args.get("per_page"), "per_page") or 10
    if per_page > 50:
        raise ValueError("per_page tối đa là 50.")

    # Verify attempt_id belongs to current user if supplied
    if attempt_id is not None:
        att = db.session.get(Attempt, attempt_id)
        if att is None or att.user_id != g.current_user.id:
            raise LookupError("Không tìm thấy bài làm.")

    return {
        "search": search,
        "subject_id": subject_id,
        "lesson_id": lesson_id,
        "difficulty": difficulty,
        "status": status,
        "due_only": due_only,
        "sort": sort,
        "attempt_id": attempt_id,
        "page": page,
        "per_page": per_page,
    }


# ---------------- HTML PAGES ----------------

@notebook_bp.get("/mistakes")
@login_required
def mistakes_page():
    return render_template(
        "mistakes.html",
        user=g.current_user,
        initial_attempt_id=request.args.get("attempt_id", ""),
        initial_subject_id=request.args.get("subject_id", ""),
    )


@notebook_bp.get("/remediation/<int:session_id>")
@login_required
def remediation_page(session_id):
    rem_sess = db.session.get(RemediationSession, session_id)
    if rem_sess is None or rem_sess.user_id != g.current_user.id:
        return error_response("Không tìm thấy phiên luyện tập.", status=404)
    attempt = db.session.get(Attempt, rem_sess.attempt_id)
    if attempt is not None and attempt.status == "completed":
        return render_template(
            "remediation_results.html",
            user=g.current_user,
            session_id=session_id,
        )
    return render_template(
        "remediation.html",
        user=g.current_user,
        session_id=session_id,
    )


@notebook_bp.get("/remediation/<int:session_id>/results")
@login_required
def remediation_results_page(session_id):
    rem_sess = db.session.get(RemediationSession, session_id)
    if rem_sess is None or rem_sess.user_id != g.current_user.id:
        return error_response("Không tìm thấy phiên luyện tập.", status=404)
    return render_template(
        "remediation_results.html",
        user=g.current_user,
        session_id=session_id,
    )


# ---------------- MISTAKE NOTEBOOK APIs ----------------

@notebook_bp.get("/api/mistakes/filters")
@login_required
def api_mistake_filters():
    data = get_available_filters(g.current_user.id)
    return success_response(data)


@notebook_bp.get("/api/mistakes/summary")
@login_required
def api_mistakes_summary():
    try:
        args = _parse_filter_args()
    except LookupError as exc:
        return error_response(str(exc), status=404)
    except ValueError as exc:
        return error_response(str(exc), status=400)

    summary = get_mistakes_summary(
        g.current_user.id,
        search=args["search"],
        subject_id=args["subject_id"],
        lesson_id=args["lesson_id"],
        difficulty=args["difficulty"],
        attempt_id=args["attempt_id"],
    )
    return success_response(summary)


@notebook_bp.get("/api/mistakes")
@login_required
def api_list_mistakes():
    try:
        args = _parse_filter_args()
    except LookupError as exc:
        return error_response(str(exc), status=404)
    except ValueError as exc:
        return error_response(str(exc), status=400)

    items, pag = list_mistakes(
        g.current_user.id,
        search=args["search"],
        subject_id=args["subject_id"],
        lesson_id=args["lesson_id"],
        difficulty=args["difficulty"],
        status=args["status"],
        due_only=args["due_only"],
        sort=args["sort"],
        attempt_id=args["attempt_id"],
        page=args["page"],
        per_page=args["per_page"],
    )
    return success_response(
        [serialize_mistake_list_item(it) for it in items],
        pagination=pag,
    )


@notebook_bp.get("/api/mistakes/<int:question_id>")
@login_required
def api_mistake_detail(question_id):
    try:
        page = _parse_optional_int(request.args.get("page"), "page") or 1
        per_page = _parse_optional_int(request.args.get("per_page"), "per_page") or 10
        if per_page > 50:
            raise ValueError("per_page tối đa là 50.")
    except ValueError as exc:
        return error_response(str(exc), status=400)

    detail = get_mistake_detail(
        g.current_user.id, question_id, page=page, per_page=per_page
    )
    if detail is None:
        return error_response("Không tìm thấy câu sai trong sổ tay của bạn.", status=404)
    return success_response(serialize_mistake_detail(detail))


def _user_has_mistake(user_id: int, question_id: int) -> bool:
    from sqlalchemy import select
    from app.models import AttemptAnswer

    found = db.session.scalar(
        select(AttemptAnswer.id)
        .join(Attempt, Attempt.id == AttemptAnswer.attempt_id)
        .where(
            Attempt.user_id == user_id,
            Attempt.status == "completed",
            AttemptAnswer.question_id == question_id,
            AttemptAnswer.selected_option_id.is_not(None),
            AttemptAnswer.is_correct.is_(False),
        )
        .limit(1)
    )
    return found is not None


@notebook_bp.patch("/api/mistakes/<int:question_id>/note")
@login_required
def api_update_mistake_note(question_id):
    if not _user_has_mistake(g.current_user.id, question_id):
        return error_response("Không tìm thấy câu sai trong sổ tay của bạn.", status=404)

    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return error_response("Request body phải là JSON.", status=400)

    if "note" not in body:
        return error_response("Thiếu trường 'note'.", status=400)
    if "note_version" not in body:
        return error_response("Thiếu trường 'note_version'.", status=400)

    raw_version = body["note_version"]
    if isinstance(raw_version, bool) or not isinstance(raw_version, int) or raw_version < 0:
        return error_response("note_version phải là số nguyên >= 0.", status=400)

    try:
        row, conflict = save_note(
            g.current_user.id,
            question_id,
            body["note"],
            expected_version=raw_version,
        )
    except ValueError as exc:
        return error_response(str(exc), status=400)

    if conflict:
        return error_response(
            "Ghi chú đã được cập nhật ở một tab/thiết bị khác. Nội dung bạn đang nhập vẫn được giữ lại.",
            status=409,
            data={
                "server_note": row.note if row else "",
                "server_note_version": int(row.note_version) if row else 0,
            },
        )

    return success_response(
        {
            "question_id": question_id,
            "note": row.note or "",
            "note_version": int(row.note_version),
            "note_updated_at": ensure_utc(row.note_updated_at).isoformat() if row.note_updated_at else None,
        },
        "Đã lưu ghi chú.",
    )


@notebook_bp.patch("/api/mistakes/<int:question_id>/mastery")
@login_required
def api_update_mistake_mastery(question_id):
    if not _user_has_mistake(g.current_user.id, question_id):
        return error_response("Không tìm thấy câu sai trong sổ tay của bạn.", status=404)

    body = request.get_json(silent=True)
    if not isinstance(body, dict) or not isinstance(body.get("mastered"), bool):
        return error_response("Trường 'mastered' phải là kiểu boolean tường minh (true/false).", status=400)

    row = set_manual_mastery(g.current_user.id, question_id, body["mastered"])
    ref_now = now_utc()
    if row.mastered_at is not None:
        status = "MASTERED"
    elif row.last_reviewed_at is None or (
        row.last_wrong_at is not None and ensure_utc(row.last_reviewed_at) <= ensure_utc(row.last_wrong_at)
    ):
        status = "NEW"
    else:
        status = "REVIEWING"
    return success_response(
        {
            "question_id": question_id,
            "status": status,
            "mastered": row.mastered_at is not None,
            "mastered_at": ensure_utc(row.mastered_at).isoformat() if row.mastered_at else None,
            "mastery_source": row.mastery_source,
            "correct_streak": int(row.correct_streak),
            "next_review_at": ensure_utc(row.next_review_at).isoformat() if row.next_review_at else None,
            "is_due": row.next_review_at is None or ref_now >= ensure_utc(row.next_review_at),
            "note_version": int(row.note_version),
        },
        "Đã đánh dấu thành thạo." if body["mastered"] else "Đã bỏ đánh dấu thành thạo và đưa câu về cần ôn.",
    )


# ---------------- REMEDIATION SESSION APIs ----------------

@notebook_bp.post("/api/remediation/preview")
@login_required
def api_remediation_preview():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return error_response("Request body phải là JSON.", status=400)
    try:
        data = preview_remediation(g.current_user.id, body)
    except LookupError as exc:
        return error_response(str(exc), status=404)
    except ValueError as exc:
        return error_response(str(exc), status=400)
    return success_response(data)


@notebook_bp.post("/api/remediation/start")
@login_required
def api_remediation_start():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return error_response("Request body phải là JSON.", status=400)
    idem_key = request.headers.get("Idempotency-Key") or body.get("idempotency_key") or ""
    try:
        data, is_new, conflict_msg = start_remediation(
            g.current_user.id, body, idempotency_key=str(idem_key)
        )
    except LookupError as exc:
        return error_response(str(exc), status=404)
    except ValueError as exc:
        return error_response(str(exc), status=400)

    if conflict_msg:
        return error_response(conflict_msg, status=409)

    data["session_url"] = url_for("notebook.remediation_page", session_id=data["session_id"])
    data["results_url"] = url_for("notebook.remediation_results_page", session_id=data["session_id"])
    return success_response(
        data,
        "Đã tạo phiên ôn tập." if is_new else "Đã trả lại phiên ôn tập trước đó.",
        status=201 if is_new else 200,
    )


@notebook_bp.get("/api/remediation/<int:session_id>")
@login_required
def api_get_remediation(session_id):
    rem_sess = db.session.get(RemediationSession, session_id)
    if rem_sess is None or rem_sess.user_id != g.current_user.id:
        return error_response("Không tìm thấy phiên luyện tập.", status=404)
    data = serialize_session_state(rem_sess)
    data["session_url"] = url_for("notebook.remediation_page", session_id=session_id)
    data["results_url"] = url_for("notebook.remediation_results_page", session_id=session_id)
    return success_response(data)


@notebook_bp.post("/api/remediation/<int:session_id>/answer")
@login_required
def api_answer_remediation(session_id):
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return error_response("Request body phải là JSON.", status=400)
    try:
        question_id = int(body.get("question_id"))
        selected_option_id = int(body.get("selected_option_id"))
    except (TypeError, ValueError):
        return error_response("question_id và selected_option_id phải là số nguyên.", status=400)

    data, status_code, err_msg = answer_remediation_question(
        session_id, g.current_user.id, question_id, selected_option_id
    )
    if err_msg:
        return error_response(err_msg, status=status_code)
    data["results_url"] = url_for("notebook.remediation_results_page", session_id=session_id)
    return success_response(data)


@notebook_bp.post("/api/remediation/<int:session_id>/finish")
@login_required
def api_finish_remediation(session_id):
    body = request.get_json(silent=True)
    if body is None:
        body = {}
    if not isinstance(body, dict):
        return error_response("Request body phải là JSON.", status=400)
    if "abandon" in body:
        if not isinstance(body["abandon"], bool):
            return error_response("Trường 'abandon' phải là kiểu boolean (true/false).", status=400)
        abandon = body["abandon"]
    else:
        abandon = False
    data, status_code, err_msg = finish_remediation_session(
        session_id, g.current_user.id, abandon=abandon
    )
    if err_msg:
        return error_response(err_msg, status=status_code)
    data["results_url"] = url_for("notebook.remediation_results_page", session_id=session_id)
    data["notebook_url"] = url_for("notebook.mistakes_page")
    return success_response(data)


@notebook_bp.get("/api/remediation/<int:session_id>/results")
@login_required
def api_remediation_results(session_id):
    results, status_code, err_msg = get_remediation_results(session_id, g.current_user.id)
    if err_msg:
        return error_response(err_msg, status=status_code)
    return success_response(results)
