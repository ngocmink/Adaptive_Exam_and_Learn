"""PostgreSQL-backed read queries for the Smart Mistake Notebook.

All GET queries are strictly read-only and avoid N+1 / loading full options into memory.
"""
from sqlalchemy import and_, exists, func, or_, select
from sqlalchemy.orm import selectinload

from app.common.adaptive import ADAPTIVE_MARKER, is_usable_question
from app.extensions import db
from app.models import (
    Assessment,
    Attempt,
    AttemptAnswer,
    Lesson,
    MistakeProgress,
    Question,
    QuestionLesson,
    QuestionOption,
    Subject,
)
from app.notebook.constants import (
    REMEDIATION_MARKER,
    ensure_utc,
    now_utc,
)
from app.notebook.review_service import compute_progress_snapshot_from_history


def _escape_like(value: str) -> str:
    return value.replace("!", "!!").replace("%", "!%").replace("_", "!_")


def _unaccent_contains(column, search: str):
    escaped = _escape_like(search)
    return func.unaccent(func.coalesce(column, "")).ilike(
        func.unaccent(f"%{escaped}%"), escape="!"
    )


def _wrong_events_subquery(user_id: int):
    """Per-question aggregation of valid completed wrong answers for user_id."""
    ev_time = func.coalesce(Attempt.submit_time, Attempt.start_time)
    return (
        select(
            AttemptAnswer.question_id.label("question_id"),
            func.count(AttemptAnswer.id).label("wrong_count"),
            func.max(ev_time).label("last_wrong_at"),
        )
        .join(Attempt, Attempt.id == AttemptAnswer.attempt_id)
        .where(
            Attempt.user_id == user_id,
            Attempt.status == "completed",
            AttemptAnswer.selected_option_id.is_not(None),
            AttemptAnswer.is_correct.is_(False),
        )
        .group_by(AttemptAnswer.question_id)
        .subquery("wrong_agg")
    )


def _usable_options_subquery():
    """Aggregate option validity per question in SQL so list/summary never load Question.options."""
    return (
        select(
            QuestionOption.question_id.label("question_id"),
            func.count(QuestionOption.id).label("option_count"),
            func.count(QuestionOption.id).filter(QuestionOption.is_correct.is_(True)).label("correct_count"),
        )
        .group_by(QuestionOption.question_id)
        .subquery("opt_agg")
    )


def _apply_common_filters(stmt, *, search=None, subject_id=None, lesson_id=None, difficulty=None, attempt_id=None, user_id=None):
    if subject_id is not None:
        stmt = stmt.where(Question.subject_id == subject_id)

    if lesson_id is not None:
        stmt = stmt.where(
            exists(
                select(1).where(
                    QuestionLesson.question_id == Question.id,
                    QuestionLesson.lesson_id == lesson_id,
                )
            )
        )

    if difficulty is not None:
        stmt = stmt.where(Question.difficulty == difficulty)

    if attempt_id is not None and user_id is not None:
        stmt = stmt.where(
            exists(
                select(1)
                .select_from(AttemptAnswer)
                .join(Attempt, Attempt.id == AttemptAnswer.attempt_id)
                .where(
                    AttemptAnswer.question_id == Question.id,
                    AttemptAnswer.attempt_id == attempt_id,
                    Attempt.user_id == user_id,
                    Attempt.status == "completed",
                    AttemptAnswer.selected_option_id.is_not(None),
                    AttemptAnswer.is_correct.is_(False),
                )
            )
        )

    if search:
        lesson_match = exists(
            select(1)
            .select_from(QuestionLesson)
            .join(Lesson, Lesson.id == QuestionLesson.lesson_id)
            .where(
                QuestionLesson.question_id == Question.id,
                or_(
                    _unaccent_contains(Lesson.title, search),
                    _unaccent_contains(Lesson.code, search),
                ),
            )
        )
        stmt = stmt.where(
            or_(
                _unaccent_contains(Question.content, search),
                _unaccent_contains(Question.topic, search),
                _unaccent_contains(Subject.name, search),
                lesson_match,
            )
        )

    return stmt


def _batch_load_history_events(user_id: int, question_ids):
    if not question_ids:
        return {}
    rows = db.session.execute(
        select(
            AttemptAnswer.question_id,
            Attempt.submit_time,
            Attempt.start_time,
            Attempt.id,
            AttemptAnswer.is_correct,
        )
        .join(Attempt, Attempt.id == AttemptAnswer.attempt_id)
        .where(
            Attempt.user_id == user_id,
            Attempt.status == "completed",
            AttemptAnswer.question_id.in_(question_ids),
            AttemptAnswer.selected_option_id.is_not(None),
            AttemptAnswer.is_correct.is_not(None),
        )
        .order_by(
            AttemptAnswer.question_id.asc(),
            func.coalesce(Attempt.submit_time, Attempt.start_time).asc(),
            Attempt.id.asc(),
        )
    ).all()
    grouped = {qid: [] for qid in question_ids}
    for r in rows:
        grouped[r.question_id].append(
            (ensure_utc(r.submit_time or r.start_time), r.id, bool(r.is_correct))
        )
    return grouped


def _batch_load_lessons(question_ids):
    if not question_ids:
        return {}
    rows = db.session.execute(
        select(QuestionLesson.question_id, Lesson.id, Lesson.code, Lesson.title)
        .join(Lesson, Lesson.id == QuestionLesson.lesson_id)
        .where(QuestionLesson.question_id.in_(question_ids))
        .order_by(Lesson.order_num.asc(), Lesson.id.asc())
    ).all()
    grouped = {qid: [] for qid in question_ids}
    for r in rows:
        grouped[r.question_id].append({"id": r.id, "code": r.code, "title": r.title})
    return grouped


def _batch_load_last_wrong_attempt_id(user_id: int, question_ids):
    if not question_ids:
        return {}
    ev_time = func.coalesce(Attempt.submit_time, Attempt.start_time)
    rn = func.row_number().over(
        partition_by=AttemptAnswer.question_id,
        order_by=(ev_time.desc(), Attempt.id.desc(), AttemptAnswer.id.desc()),
    ).label("rn")
    sub = (
        select(AttemptAnswer.question_id, Attempt.id.label("attempt_id"), rn)
        .join(Attempt, Attempt.id == AttemptAnswer.attempt_id)
        .where(
            Attempt.user_id == user_id,
            Attempt.status == "completed",
            AttemptAnswer.question_id.in_(question_ids),
            AttemptAnswer.selected_option_id.is_not(None),
            AttemptAnswer.is_correct.is_(False),
        )
        .subquery("lw")
    )
    rows = db.session.execute(
        select(sub.c.question_id, sub.c.attempt_id).where(sub.c.rn == 1)
    ).all()
    return {r.question_id: r.attempt_id for r in rows}


def _needs_history_bootstrap(mp_row) -> bool:
    return mp_row is None or (
        mp_row.last_processed_attempt_id is None
        and mp_row.last_wrong_at is None
        and mp_row.mastered_at is None
        and mp_row.unmastered_at is None
    )


def get_available_filters(user_id: int):
    wrong_agg = _wrong_events_subquery(user_id)
    subj_rows = db.session.execute(
        select(Subject.id, Subject.code, Subject.name, func.count(wrong_agg.c.question_id))
        .join(Question, Question.subject_id == Subject.id)
        .join(wrong_agg, wrong_agg.c.question_id == Question.id)
        .group_by(Subject.id, Subject.code, Subject.name)
        .order_by(Subject.name.asc(), Subject.id.asc())
    ).all()

    lesson_rows = db.session.execute(
        select(
            Lesson.id,
            Lesson.subject_id,
            Lesson.code,
            Lesson.title,
            func.count(func.distinct(wrong_agg.c.question_id)),
        )
        .join(QuestionLesson, QuestionLesson.lesson_id == Lesson.id)
        .join(wrong_agg, wrong_agg.c.question_id == QuestionLesson.question_id)
        .group_by(Lesson.id, Lesson.subject_id, Lesson.code, Lesson.title)
        .order_by(Lesson.subject_id.asc(), Lesson.order_num.asc(), Lesson.id.asc())
    ).all()

    return {
        "subjects": [
            {"id": r[0], "code": r[1], "name": r[2], "mistake_count": int(r[3])}
            for r in subj_rows
        ],
        "lessons": [
            {
                "id": r[0],
                "subject_id": r[1],
                "code": r[2],
                "title": r[3],
                "mistake_count": int(r[4]),
            }
            for r in lesson_rows
        ],
    }


def _fetch_filtered_mistake_rows(
    user_id: int,
    *,
    search=None,
    subject_id=None,
    lesson_id=None,
    difficulty=None,
    attempt_id=None,
    order_by=None,
    limit=None,
    offset=None,
):
    """Fetch filtered mistake rows without loading Question.options (L03 optimization)."""
    wrong_agg = _wrong_events_subquery(user_id)
    opt_agg = _usable_options_subquery()
    stmt = (
        select(
            Question.id.label("question_id"),
            Question.subject_id,
            Question.topic,
            Question.content,
            Question.difficulty,
            Question.is_active.label("q_is_active"),
            Subject.name.label("subject_name"),
            Subject.is_active.label("s_is_active"),
            wrong_agg.c.wrong_count,
            wrong_agg.c.last_wrong_at,
            func.coalesce(opt_agg.c.option_count, 0).label("option_count"),
            func.coalesce(opt_agg.c.correct_count, 0).label("correct_count"),
            MistakeProgress,
        )
        .join(wrong_agg, wrong_agg.c.question_id == Question.id)
        .join(Subject, Subject.id == Question.subject_id)
        .outerjoin(opt_agg, opt_agg.c.question_id == Question.id)
        .outerjoin(
            MistakeProgress,
            and_(
                MistakeProgress.user_id == user_id,
                MistakeProgress.question_id == Question.id,
            ),
        )
    )
    stmt = _apply_common_filters(
        stmt,
        search=search,
        subject_id=subject_id,
        lesson_id=lesson_id,
        difficulty=difficulty,
        attempt_id=attempt_id,
        user_id=user_id,
    )
    if order_by is not None:
        stmt = stmt.order_by(*order_by)
    if limit is not None:
        stmt = stmt.limit(limit)
    if offset is not None:
        stmt = stmt.offset(offset)
    return db.session.execute(stmt).all()


def _count_filtered_mistakes(
    user_id: int,
    *,
    search=None,
    subject_id=None,
    lesson_id=None,
    difficulty=None,
    attempt_id=None,
) -> int:
    wrong_agg = _wrong_events_subquery(user_id)
    stmt = (
        select(func.count(Question.id))
        .join(wrong_agg, wrong_agg.c.question_id == Question.id)
        .join(Subject, Subject.id == Question.subject_id)
    )
    stmt = _apply_common_filters(
        stmt,
        search=search,
        subject_id=subject_id,
        lesson_id=lesson_id,
        difficulty=difficulty,
        attempt_id=attempt_id,
        user_id=user_id,
    )
    return int(db.session.scalar(stmt) or 0)


def get_mistakes_summary(
    user_id: int,
    *,
    search=None,
    subject_id=None,
    lesson_id=None,
    difficulty=None,
    attempt_id=None,
    now=None,
):
    ref_now = ensure_utc(now or now_utc())
    rows = _fetch_filtered_mistake_rows(
        user_id,
        search=search,
        subject_id=subject_id,
        lesson_id=lesson_id,
        difficulty=difficulty,
        attempt_id=attempt_id,
    )

    if not rows:
        return {
            "total_unique_mistakes": 0,
            "needs_remediation": 0,
            "new_count": 0,
            "reviewing_count": 0,
            "mastered_count": 0,
            "due_count": 0,
            "total_wrong_attempts": 0,
            "progress_percent": 0.0,
            "topic_breakdown": [],
            "multi_lesson_note": "Một câu hỏi có thể thuộc nhiều bài học/chủ đề nên tổng số trên biểu đồ có thể lớn hơn tổng câu duy nhất.",
        }

    missing_qids = [r.question_id for r in rows if _needs_history_bootstrap(r.MistakeProgress)]
    events_map = _batch_load_history_events(user_id, missing_qids)
    lessons_map = _batch_load_lessons([r.question_id for r in rows])

    new_count = 0
    reviewing_count = 0
    mastered_count = 0
    due_count = 0
    total_wrong_attempts = 0
    topic_buckets = {}

    for r in rows:
        total_wrong_attempts += int(r.wrong_count or 0)
        snap = compute_progress_snapshot_from_history(
            events_map.get(r.question_id, []), r.MistakeProgress, now=ref_now
        )
        status = snap["status"]
        if status == "MASTERED":
            mastered_count += 1
        elif status == "NEW":
            new_count += 1
        else:
            reviewing_count += 1

        can_prac = bool(
            r.s_is_active and r.q_is_active and r.option_count == 4 and r.correct_count == 1
        )
        if can_prac and snap["is_due"]:
            due_count += 1

        q_lessons = lessons_map.get(r.question_id, [])
        if q_lessons:
            for l_info in q_lessons:
                key = f"lesson:{l_info['id']}"
                b = topic_buckets.setdefault(
                    key,
                    {
                        "label": f"{l_info['code']}: {l_info['title']}",
                        "subject_name": r.subject_name,
                        "unique_questions": 0,
                        "wrong_attempts": 0,
                        "needs_remediation": 0,
                        "mastered": 0,
                    },
                )
                b["unique_questions"] += 1
                b["wrong_attempts"] += int(r.wrong_count or 0)
                if status == "MASTERED":
                    b["mastered"] += 1
                else:
                    b["needs_remediation"] += 1
        else:
            topic_label = (r.topic or "").strip() or f"{r.subject_name} (chưa gán bài)"
            key = f"topic:{r.subject_id}:{topic_label}"
            b = topic_buckets.setdefault(
                key,
                {
                    "label": topic_label,
                    "subject_name": r.subject_name,
                    "unique_questions": 0,
                    "wrong_attempts": 0,
                    "needs_remediation": 0,
                    "mastered": 0,
                },
            )
            b["unique_questions"] += 1
            b["wrong_attempts"] += int(r.wrong_count or 0)
            if status == "MASTERED":
                b["mastered"] += 1
            else:
                b["needs_remediation"] += 1

    total_unique = new_count + reviewing_count + mastered_count
    needs_rem = new_count + reviewing_count
    progress_pct = round((mastered_count / total_unique) * 100, 1) if total_unique > 0 else 0.0

    topic_breakdown = sorted(
        topic_buckets.values(),
        key=lambda b: (-b["needs_remediation"], -b["wrong_attempts"], b["label"]),
    )[:10]

    return {
        "total_unique_mistakes": total_unique,
        "needs_remediation": needs_rem,
        "new_count": new_count,
        "reviewing_count": reviewing_count,
        "mastered_count": mastered_count,
        "due_count": due_count,
        "total_wrong_attempts": total_wrong_attempts,
        "progress_percent": progress_pct,
        "topic_breakdown": topic_breakdown,
        "multi_lesson_note": "Một câu hỏi có thể thuộc nhiều bài học/chủ đề nên tổng số trên biểu đồ có thể lớn hơn tổng câu duy nhất.",
    }


def _sql_order_for_sort(sort: str, wrong_agg):
    if sort == "oldest":
        return (wrong_agg.c.last_wrong_at.asc(), Question.id.asc())
    if sort == "most_wrong":
        return (wrong_agg.c.wrong_count.desc(), wrong_agg.c.last_wrong_at.desc(), Question.id.asc())
    if sort == "least_wrong":
        return (wrong_agg.c.wrong_count.asc(), Question.id.asc())
    if sort == "difficulty_desc":
        return (Question.difficulty.desc(), Question.id.asc())
    if sort == "difficulty_asc":
        return (Question.difficulty.asc(), Question.id.asc())
    return (wrong_agg.c.last_wrong_at.desc(), Question.id.asc())


def list_mistakes(
    user_id: int,
    *,
    search=None,
    subject_id=None,
    lesson_id=None,
    difficulty=None,
    status=None,
    due_only=False,
    sort="recent",
    attempt_id=None,
    page=1,
    per_page=10,
    now=None,
):
    """Return paginated mistake cards without loading Question.options.

    Uses SQL-level LIMIT/OFFSET directly when no derived status/due filter is active (L03).
    """
    ref_now = ensure_utc(now or now_utc())
    wrong_agg = _wrong_events_subquery(user_id)
    can_sql_paginate = (not status) and (not due_only) and (sort != "due_first")

    if can_sql_paginate:
        total = _count_filtered_mistakes(
            user_id,
            search=search,
            subject_id=subject_id,
            lesson_id=lesson_id,
            difficulty=difficulty,
            attempt_id=attempt_id,
        )
        total_pages = (total + per_page - 1) // per_page if total > 0 else 0
        # Build order expressions against the same wrong_agg alias created inside _fetch_filtered_mistake_rows
        opt_agg = _usable_options_subquery()
        stmt = (
            select(
                Question.id.label("question_id"),
                Question.subject_id,
                Question.topic,
                Question.content,
                Question.difficulty,
                Question.is_active.label("q_is_active"),
                Subject.name.label("subject_name"),
                Subject.is_active.label("s_is_active"),
                wrong_agg.c.wrong_count,
                wrong_agg.c.last_wrong_at,
                func.coalesce(opt_agg.c.option_count, 0).label("option_count"),
                func.coalesce(opt_agg.c.correct_count, 0).label("correct_count"),
                MistakeProgress,
            )
            .join(wrong_agg, wrong_agg.c.question_id == Question.id)
            .join(Subject, Subject.id == Question.subject_id)
            .outerjoin(opt_agg, opt_agg.c.question_id == Question.id)
            .outerjoin(
                MistakeProgress,
                and_(
                    MistakeProgress.user_id == user_id,
                    MistakeProgress.question_id == Question.id,
                ),
            )
        )
        stmt = _apply_common_filters(
            stmt,
            search=search,
            subject_id=subject_id,
            lesson_id=lesson_id,
            difficulty=difficulty,
            attempt_id=attempt_id,
            user_id=user_id,
        )
        stmt = (
            stmt.order_by(*_sql_order_for_sort(sort, wrong_agg))
            .limit(per_page)
            .offset((page - 1) * per_page)
        )
        page_rows = db.session.execute(stmt).all()
        missing_qids = [r.question_id for r in page_rows if _needs_history_bootstrap(r.MistakeProgress)]
        events_map = _batch_load_history_events(user_id, missing_qids)
        page_items = []
        for r in page_rows:
            mp_row = r.MistakeProgress
            snap = compute_progress_snapshot_from_history(
                events_map.get(r.question_id, []), mp_row, now=ref_now
            )
            can_prac = bool(
                r.s_is_active and r.q_is_active and r.option_count == 4 and r.correct_count == 1
            )
            page_items.append(
                {
                    "question_id": r.question_id,
                    "subject_id": r.subject_id,
                    "subject_name": r.subject_name,
                    "topic": r.topic,
                    "content": r.content,
                    "difficulty": float(r.difficulty),
                    "is_active": bool(r.q_is_active and r.s_is_active),
                    "can_practice": can_prac,
                    "wrong_count": int(r.wrong_count or 0),
                    "last_wrong_at": ensure_utc(r.last_wrong_at),
                    "status": snap["status"],
                    "correct_streak": snap["correct_streak"],
                    "next_review_at": snap["next_review_at"],
                    "mastered_at": snap["mastered_at"],
                    "mastery_source": snap["mastery_source"],
                    "is_due": snap["is_due"],
                    "note": mp_row.note if mp_row else None,
                    "note_version": int(mp_row.note_version) if mp_row else 0,
                }
            )
    else:
        rows = _fetch_filtered_mistake_rows(
            user_id,
            search=search,
            subject_id=subject_id,
            lesson_id=lesson_id,
            difficulty=difficulty,
            attempt_id=attempt_id,
        )
        missing_qids = [r.question_id for r in rows if _needs_history_bootstrap(r.MistakeProgress)]
        events_map = _batch_load_history_events(user_id, missing_qids)
        items = []
        for r in rows:
            mp_row = r.MistakeProgress
            snap = compute_progress_snapshot_from_history(
                events_map.get(r.question_id, []), mp_row, now=ref_now
            )
            can_prac = bool(
                r.s_is_active and r.q_is_active and r.option_count == 4 and r.correct_count == 1
            )
            if status and snap["status"] != status:
                continue
            if due_only and not (can_prac and snap["is_due"]):
                continue
            items.append(
                {
                    "question_id": r.question_id,
                    "subject_id": r.subject_id,
                    "subject_name": r.subject_name,
                    "topic": r.topic,
                    "content": r.content,
                    "difficulty": float(r.difficulty),
                    "is_active": bool(r.q_is_active and r.s_is_active),
                    "can_practice": can_prac,
                    "wrong_count": int(r.wrong_count or 0),
                    "last_wrong_at": ensure_utc(r.last_wrong_at),
                    "status": snap["status"],
                    "correct_streak": snap["correct_streak"],
                    "next_review_at": snap["next_review_at"],
                    "mastered_at": snap["mastered_at"],
                    "mastery_source": snap["mastery_source"],
                    "is_due": snap["is_due"],
                    "note": mp_row.note if mp_row else None,
                    "note_version": int(mp_row.note_version) if mp_row else 0,
                }
            )
        if sort == "oldest":
            items.sort(key=lambda x: (x["last_wrong_at"] or ref_now, x["question_id"]))
        elif sort == "most_wrong":
            items.sort(key=lambda x: (-x["wrong_count"], -(x["last_wrong_at"].timestamp() if x["last_wrong_at"] else 0), x["question_id"]))
        elif sort == "least_wrong":
            items.sort(key=lambda x: (x["wrong_count"], x["question_id"]))
        elif sort == "difficulty_desc":
            items.sort(key=lambda x: (-x["difficulty"], x["question_id"]))
        elif sort == "difficulty_asc":
            items.sort(key=lambda x: (x["difficulty"], x["question_id"]))
        elif sort == "due_first":
            items.sort(
                key=lambda x: (
                    0 if (x["can_practice"] and x["is_due"]) else 1,
                    x["next_review_at"].timestamp() if x["next_review_at"] else 0,
                    -x["wrong_count"],
                    x["question_id"],
                )
            )
        else:
            items.sort(
                key=lambda x: (
                    -(x["last_wrong_at"].timestamp() if x["last_wrong_at"] else 0),
                    x["question_id"],
                )
            )
        total = len(items)
        total_pages = (total + per_page - 1) // per_page if total > 0 else 0
        start = (page - 1) * per_page
        page_items = items[start : start + per_page]

    page_qids = [x["question_id"] for x in page_items]
    lessons_map = _batch_load_lessons(page_qids)
    last_attempt_map = _batch_load_last_wrong_attempt_id(user_id, page_qids)
    for x in page_items:
        x["lessons"] = lessons_map.get(x["question_id"], [])
        x["last_attempt_id"] = last_attempt_map.get(x["question_id"])

    return page_items, {
        "page": page,
        "limit": per_page,
        "total_records": total,
        "total_pages": total_pages,
    }


def get_mistake_detail(user_id: int, question_id: int, *, page=1, per_page=10, now=None):
    """Return full detail for one mistaken question + paginated attempt history (H01 fixed)."""
    ref_now = ensure_utc(now or now_utc())

    wrong_count = db.session.scalar(
        select(func.count(AttemptAnswer.id))
        .join(Attempt, Attempt.id == AttemptAnswer.attempt_id)
        .where(
            Attempt.user_id == user_id,
            Attempt.status == "completed",
            AttemptAnswer.question_id == question_id,
            AttemptAnswer.selected_option_id.is_not(None),
            AttemptAnswer.is_correct.is_(False),
        )
    ) or 0
    if wrong_count == 0:
        return None

    question = db.session.scalar(
        select(Question)
        .options(selectinload(Question.options), selectinload(Question.subject))
        .where(Question.id == question_id)
    )
    if question is None:
        return None

    ev_time = func.coalesce(Attempt.submit_time, Attempt.start_time)
    last_wrong_row = db.session.execute(
        select(AttemptAnswer.selected_option_id, ev_time.label("submitted_at"))
        .join(Attempt, Attempt.id == AttemptAnswer.attempt_id)
        .where(
            Attempt.user_id == user_id,
            Attempt.status == "completed",
            AttemptAnswer.question_id == question_id,
            AttemptAnswer.selected_option_id.is_not(None),
            AttemptAnswer.is_correct.is_(False),
        )
        .order_by(ev_time.desc(), Attempt.id.desc(), AttemptAnswer.id.desc())
        .limit(1)
    ).first()

    last_wrong_opt_id = last_wrong_row.selected_option_id if last_wrong_row else None
    last_wrong_at = ensure_utc(last_wrong_row.submitted_at) if last_wrong_row else None
    opt_ids = {o.id for o in question.options}
    last_wrong_option_missing = (
        last_wrong_opt_id is not None and last_wrong_opt_id not in opt_ids
    )

    mp_row = db.session.get(MistakeProgress, (user_id, question_id))
    events = _batch_load_history_events(user_id, [question_id]).get(question_id, [])
    snap = compute_progress_snapshot_from_history(events, mp_row, now=ref_now)

    # H01: Explicit COUNT + LIMIT/OFFSET with mappings() instead of scalar db.paginate()
    hist_base_where = (
        Attempt.user_id == user_id,
        Attempt.status == "completed",
        AttemptAnswer.question_id == question_id,
        AttemptAnswer.selected_option_id.is_not(None),
        AttemptAnswer.is_correct.is_not(None),
    )
    hist_total = int(
        db.session.scalar(
            select(func.count(AttemptAnswer.id))
            .join(Attempt, Attempt.id == AttemptAnswer.attempt_id)
            .where(*hist_base_where)
        )
        or 0
    )
    hist_total_pages = (hist_total + per_page - 1) // per_page if hist_total > 0 else 0
    hist_rows = db.session.execute(
        select(
            Attempt.id.label("attempt_id"),
            Assessment.title.label("assessment_title"),
            Assessment.type.label("assessment_type"),
            Assessment.description.label("assessment_description"),
            AttemptAnswer.is_correct.label("is_correct"),
            AttemptAnswer.selected_option_id.label("selected_option_id"),
            ev_time.label("submitted_at"),
        )
        .join(Attempt, Attempt.id == AttemptAnswer.attempt_id)
        .join(Assessment, Assessment.id == Attempt.assessment_id)
        .where(*hist_base_where)
        .order_by(ev_time.desc(), Attempt.id.desc(), AttemptAnswer.id.desc())
        .limit(per_page)
        .offset((page - 1) * per_page)
    ).mappings().all()

    lessons = _batch_load_lessons([question_id]).get(question_id, [])
    subj = question.subject
    can_prac = bool(subj and subj.is_active and is_usable_question(question))

    return {
        "question_id": question.id,
        "subject_id": question.subject_id,
        "subject_name": subj.name if subj else "",
        "topic": question.topic,
        "lessons": lessons,
        "content": question.content,
        "difficulty": float(question.difficulty),
        "is_active": bool(question.is_active and (subj.is_active if subj else True)),
        "can_practice": can_prac,
        "explanation": question.explanation,
        "wrong_count": int(wrong_count),
        "last_wrong_at": last_wrong_at,
        "last_wrong_option_id": last_wrong_opt_id,
        "last_wrong_option_missing": last_wrong_option_missing,
        "options": [
            {"id": o.id, "content": o.content, "is_correct": bool(o.is_correct)}
            for o in question.options
        ],
        "status": snap["status"],
        "correct_streak": snap["correct_streak"],
        "last_reviewed_at": snap["last_reviewed_at"],
        "next_review_at": snap["next_review_at"],
        "mastered_at": snap["mastered_at"],
        "mastery_source": snap["mastery_source"],
        "is_due": snap["is_due"],
        "note": mp_row.note if mp_row else None,
        "note_version": int(mp_row.note_version) if mp_row else 0,
        "note_updated_at": ensure_utc(mp_row.note_updated_at) if mp_row else None,
        "snapshot_notice": (
            "Nội dung và phương án hiển thị theo phiên bản câu hỏi hiện tại."
            + (
                " Không thể phục dựng phương án cũ đã chọn do phương án không còn tồn tại."
                if last_wrong_option_missing
                else ""
            )
        ),
        "history": [
            {
                "attempt_id": r["attempt_id"],
                "assessment_title": r["assessment_title"],
                "assessment_type": r["assessment_type"],
                "is_remediation": r["assessment_description"] == REMEDIATION_MARKER,
                "is_adaptive": r["assessment_description"] == ADAPTIVE_MARKER,
                "is_correct": bool(r["is_correct"]),
                "selected_option_id": r["selected_option_id"],
                "submitted_at": ensure_utc(r["submitted_at"]),
            }
            for r in hist_rows
        ],
        "history_pagination": {
            "page": page,
            "limit": per_page,
            "total_records": hist_total,
            "total_pages": hist_total_pages,
        },
    }
