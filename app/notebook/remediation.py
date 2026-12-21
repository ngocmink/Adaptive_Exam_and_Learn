"""Adaptive Remediation & Mistakes-Only practice session engine."""
import hashlib
import json
import random
from math import floor

from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import selectinload

from app.common.adaptive import (
    is_usable_question,
    level_tier_label,
    update_adaptive_level,
)
from app.extensions import db
from app.models import (
    Assessment,
    Attempt,
    AttemptAnswer,
    Lesson,
    MistakeProgress,
    Question,
    QuestionLesson,
    RemediationSession,
    Subject,
)
from app.notebook.constants import (
    REMEDIATION_MARKER,
    VALID_CRITERIA,
    VALID_MODES,
    ensure_utc,
    now_utc,
)
from app.notebook.review_service import (
    apply_attempt_progress,
    compute_progress_snapshot_from_history,
)
from app.notebook.serializers import serialize_remediation_question


# ---------- Quota calculation (Largest Remainder Method) ----------

QUOTA_WEIGHTS = (
    ("mistake", 0.50),
    ("weak_topic", 0.30),
    ("challenge", 0.20),
)


def compute_base_quotas(total: int) -> dict[str, int]:
    """Allocate `total` into mistake (50%), weak_topic (30%), challenge (20%)
    using the largest remainder method. Ties break in order:
    mistake -> weak_topic -> challenge.

    Verified examples:
      5  -> 3 / 1 / 1  (2.5, 1.5, 1.0 -> rem .5, .5, .0 -> mistake & weak_topic tie? Wait:
            floor = 2, 1, 1 (sum 4), rem left = 1 -> tie .5 vs .5 -> mistake wins -> 3 / 1 / 1!)
      10 -> 5 / 3 / 2
      13 -> 6 / 4 / 3  (6.5, 3.9, 2.6 -> floor 6, 3, 2 sum 11, left 2 -> rem .9, .6, .5 -> weak & challenge -> 6/4/3)
      20 -> 10 / 6 / 4
    """
    if total <= 0:
        return {"mistake": 0, "weak_topic": 0, "challenge": 0}
    priority = {name: idx for idx, (name, _) in enumerate(QUOTA_WEIGHTS)}
    floors = {}
    remainders = []
    for name, weight in QUOTA_WEIGHTS:
        exact = total * weight
        f = floor(exact)
        floors[name] = f
        remainders.append((exact - f, -priority[name], name))

    remaining = total - sum(floors.values())
    remainders.sort(reverse=True)
    for i in range(remaining):
        floors[remainders[i][2]] += 1
    return floors


def rebalance_quotas(base_quotas: dict[str, int], available_counts: dict[str, int]) -> dict[str, int]:
    """Cap each group at its available count and redistribute shortfall to groups
    with spare capacity, prioritizing mistake -> weak_topic -> challenge."""
    order = ("mistake", "weak_topic", "challenge")
    assigned = {k: min(base_quotas.get(k, 0), max(0, available_counts.get(k, 0))) for k in order}
    shortfall = sum(base_quotas.get(k, 0) for k in order) - sum(assigned.values())

    if shortfall > 0:
        for k in order:
            spare = max(0, available_counts.get(k, 0) - assigned[k])
            if spare > 0:
                take = min(shortfall, spare)
                assigned[k] += take
                shortfall -= take
                if shortfall == 0:
                    break
    return assigned


# ---------- Internal Assessment container (concurrency-safe) ----------

def get_or_create_remediation_assessment(subject: Subject) -> Assessment:
    existing = db.session.scalar(
        select(Assessment).where(
            Assessment.subject_id == subject.id,
            Assessment.description == REMEDIATION_MARKER,
        )
    )
    if existing is not None:
        return existing

    container = Assessment(
        subject_id=subject.id,
        title=f"Ôn tập khắc phục lỗi sai - {subject.name}",
        description=REMEDIATION_MARKER,
        type="practice",
        duration_minutes=120,
        pass_score=50,
        created_by=None,
        is_active=False,
    )
    try:
        with db.session.begin_nested():
            db.session.add(container)
            db.session.flush()
        return container
    except IntegrityError:
        existing = db.session.scalar(
            select(Assessment).where(
                Assessment.subject_id == subject.id,
                Assessment.description == REMEDIATION_MARKER,
            )
        )
        if existing is not None:
            return existing
        raise


# ---------- Clean level estimation (excludes drafts/abandoned/unanswered) ----------

def estimate_user_level_clean(user_id: int, subject_id: int, lesson_id=None) -> dict:
    stmt = (
        select(AttemptAnswer.is_correct, Question.difficulty)
        .join(Attempt, Attempt.id == AttemptAnswer.attempt_id)
        .join(Question, Question.id == AttemptAnswer.question_id)
        .where(
            Attempt.user_id == user_id,
            Attempt.status == "completed",
            Question.subject_id == subject_id,
            AttemptAnswer.selected_option_id.is_not(None),
            AttemptAnswer.is_correct.is_not(None),
        )
    )
    if lesson_id is not None:
        stmt = stmt.where(
            Question.id.in_(
                select(QuestionLesson.question_id).where(QuestionLesson.lesson_id == lesson_id)
            )
        )
    rows = db.session.execute(
        stmt.order_by(
            func.coalesce(Attempt.submit_time, Attempt.start_time).desc(),
            Attempt.id.desc(),
            AttemptAnswer.id.desc(),
        ).limit(30)
    ).all()
    rows = list(reversed(rows))

    level = 5.0
    for is_corr, q_diff in rows:
        level = update_adaptive_level(level, float(q_diff), bool(is_corr))
    return {
        "level": round(level, 2),
        "tier": level_tier_label(level),
        "answered_count": len(rows),
    }


def _detect_weak_topics_and_lessons(user_id: int, subject_id: int, seed_qids=None):
    """Identify weak lesson_ids and topic strings from completed answered attempts.

    Prioritizes topics with higher error rate and more distinct questions attempted.
    When evidence is sparse, falls back to lessons/topics of mistaken/seed questions.
    """
    rows = db.session.execute(
        select(
            AttemptAnswer.question_id,
            AttemptAnswer.is_correct,
            Question.topic,
        )
        .join(Attempt, Attempt.id == AttemptAnswer.attempt_id)
        .join(Question, Question.id == AttemptAnswer.question_id)
        .where(
            Attempt.user_id == user_id,
            Attempt.status == "completed",
            Question.subject_id == subject_id,
            AttemptAnswer.selected_option_id.is_not(None),
            AttemptAnswer.is_correct.is_not(None),
        )
    ).all()

    q_ids = {r.question_id for r in rows}
    if seed_qids:
        q_ids.update(seed_qids)
    ql_map = {}
    if q_ids:
        for qid, lid in db.session.execute(
            select(QuestionLesson.question_id, QuestionLesson.lesson_id).where(
                QuestionLesson.question_id.in_(q_ids)
            )
        ).all():
            ql_map.setdefault(qid, set()).add(lid)

    lesson_stats = {}
    topic_stats = {}
    for r in rows:
        is_wrong = not bool(r.is_correct)
        for lid in ql_map.get(r.question_id, ()):
            s = lesson_stats.setdefault(lid, {"qids": set(), "total": 0, "wrong": 0})
            s["qids"].add(r.question_id)
            s["total"] += 1
            if is_wrong:
                s["wrong"] += 1
        t = (r.topic or "").strip()
        if t:
            s = topic_stats.setdefault(t, {"qids": set(), "total": 0, "wrong": 0})
            s["qids"].add(r.question_id)
            s["total"] += 1
            if is_wrong:
                s["wrong"] += 1

    # Weak lessons: error_rate >= 0.3 OR at least 1 wrong answer
    weak_lessons = sorted(
        [
            (lid, s["wrong"] / s["total"], len(s["qids"]))
            for lid, s in lesson_stats.items()
            if s["wrong"] > 0
        ],
        key=lambda x: (-x[1], -x[2], x[0]),
    )
    weak_lesson_ids = {x[0] for x in weak_lessons}

    weak_topics = sorted(
        [
            (t, s["wrong"] / s["total"], len(s["qids"]))
            for t, s in topic_stats.items()
            if s["wrong"] > 0
        ],
        key=lambda x: (-x[1], -x[2], x[0]),
    )
    weak_topic_names = {x[0] for x in weak_topics}

    # Include seed question lessons/topics as fallback starting points
    if seed_qids:
        for qid in seed_qids:
            for lid in ql_map.get(qid, ()):
                weak_lesson_ids.add(lid)
        for (t,) in db.session.execute(
            select(Question.topic).where(
                Question.id.in_(seed_qids), Question.topic.is_not(None)
            )
        ).all():
            if t and t.strip():
                weak_topic_names.add(t.strip())

    return weak_lesson_ids, weak_topic_names


def _make_question_snapshot(q: Question, source: str, order_num: int) -> dict:
    correct_opt = next((o for o in q.options if o.is_correct), None)
    return {
        "question_id": q.id,
        "source": source,
        "order_num": order_num,
        "snapshot": {
            "content": q.content,
            "topic": q.topic,
            "difficulty": float(q.difficulty),
            "explanation": q.explanation,
            "correct_option_id": correct_opt.id if correct_opt else None,
            "options": [{"id": o.id, "content": o.content} for o in q.options],
        },
    }


def _canonical_payload_hash(config: dict) -> str:
    canonical = json.dumps(config, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _normalize_config(body: dict):
    mode = str(body.get("mode") or "adaptive_remediation").strip()
    if mode not in VALID_MODES:
        raise ValueError("Chế độ luyện tập không hợp lệ.")

    try:
        subject_id = int(body.get("subject_id"))
    except (TypeError, ValueError):
        raise ValueError("subject_id phải là số nguyên.") from None

    subject = db.session.get(Subject, subject_id)
    if subject is None or not subject.is_active:
        raise LookupError("Không tìm thấy môn học hoạt động.")

    lesson_id = None
    raw_lesson = body.get("lesson_id")
    if raw_lesson not in (None, ""):
        try:
            lesson_id = int(raw_lesson)
        except (TypeError, ValueError):
            raise ValueError("lesson_id phải là số nguyên.") from None
        lesson = db.session.get(Lesson, lesson_id)
        if lesson is None or lesson.subject_id != subject.id:
            raise ValueError("Bài học không thuộc môn học đã chọn.")

    try:
        requested_count = int(body.get("count", 10))
    except (TypeError, ValueError):
        raise ValueError("Số câu hỏi phải là số nguyên.") from None
    if requested_count < 1 or requested_count > 50:
        raise ValueError("Số câu hỏi phải nằm trong khoảng từ 1 đến 50.")

    criterion = str(body.get("criterion") or "due").strip()
    if criterion not in VALID_CRITERIA:
        raise ValueError("Tiêu chí chọn câu không hợp lệ.")

    if "include_mastered" in body:
        raw_inc = body["include_mastered"]
        if not isinstance(raw_inc, bool):
            raise ValueError("Trường 'include_mastered' phải là kiểu boolean (true/false).")
        include_mastered = raw_inc
    else:
        include_mastered = False

    raw_selected = body.get("selected_question_ids")
    if raw_selected is None:
        raw_selected = []
    if not isinstance(raw_selected, list):
        raise ValueError("selected_question_ids phải là danh sách.")
    selected_ids = []
    seen = set()
    for val in raw_selected:
        if isinstance(val, bool) or not isinstance(val, int) or val < 1:
            raise ValueError("ID câu hỏi đã chọn phải là số nguyên dương.")
        if val not in seen:
            seen.add(val)
            selected_ids.append(val)
    selected_ids.sort()

    if criterion == "selected" and not selected_ids:
        raise ValueError("Khi chọn tiêu chí 'selected', bạn phải chọn ít nhất 1 câu hỏi.")

    if selected_ids and criterion == "due" and mode == "mistakes_only":
        criterion = "selected"

    config = {
        "mode": mode,
        "subject_id": subject.id,
        "lesson_id": lesson_id,
        "count": requested_count,
        "criterion": criterion,
        "include_mastered": include_mastered,
        "selected_question_ids": selected_ids,
    }
    return config, subject


def _build_candidate_pools(user_id: int, config: dict, now=None, rng=None):
    """Build strictly disjoint candidate question lists for mistake, weak_topic, challenge."""
    ref_now = ensure_utc(now or now_utc())
    subject_id = config["subject_id"]
    lesson_id = config["lesson_id"]
    mode = config["mode"]
    criterion = config["criterion"]
    include_mastered = config["include_mastered"]
    selected_ids = set(config["selected_question_ids"])

    # Load all active questions in subject (and lesson filter if set)
    q_stmt = (
        select(Question)
        .options(selectinload(Question.options))
        .where(Question.subject_id == subject_id, Question.is_active.is_(True))
    )
    if lesson_id is not None:
        q_stmt = q_stmt.where(
            Question.id.in_(
                select(QuestionLesson.question_id).where(QuestionLesson.lesson_id == lesson_id)
            )
        )
    all_questions = [q for q in db.session.scalars(q_stmt).all() if is_usable_question(q)]
    q_by_id = {q.id: q for q in all_questions}

    # Load user's completed answered history for this subject
    ev_time = func.coalesce(Attempt.submit_time, Attempt.start_time)
    hist_rows = db.session.execute(
        select(
            AttemptAnswer.question_id,
            ev_time.label("ev_time"),
            Attempt.id.label("attempt_id"),
            AttemptAnswer.is_correct,
        )
        .join(Attempt, Attempt.id == AttemptAnswer.attempt_id)
        .join(Question, Question.id == AttemptAnswer.question_id)
        .where(
            Attempt.user_id == user_id,
            Attempt.status == "completed",
            Question.subject_id == subject_id,
            AttemptAnswer.selected_option_id.is_not(None),
            AttemptAnswer.is_correct.is_not(None),
        )
        .order_by(ev_time.asc(), Attempt.id.asc(), AttemptAnswer.id.asc())
    ).all()

    events_by_qid = {}
    ever_answered_qids = set()
    wrong_stats = {}  # qid -> {count, last_wrong_at}
    for r in hist_rows:
        ever_answered_qids.add(r.question_id)
        events_by_qid.setdefault(r.question_id, []).append(
            (ensure_utc(r.ev_time), r.attempt_id, bool(r.is_correct))
        )
        if not r.is_correct:
            ws = wrong_stats.setdefault(r.question_id, {"count": 0, "last_wrong_at": None})
            ws["count"] += 1
            ws["last_wrong_at"] = ensure_utc(r.ev_time)

    # Progress rows
    mp_map = {}
    if wrong_stats:
        mp_map = {
            r.question_id: r
            for r in db.session.scalars(
                select(MistakeProgress).where(
                    MistakeProgress.user_id == user_id,
                    MistakeProgress.question_id.in_(list(wrong_stats.keys())),
                )
            ).all()
        }

    # Build mistake candidates (strictly user's own mistaken questions, active & usable)
    mistake_entries = []
    warnings = []
    rejected_selected = []

    if selected_ids:
        for sid in sorted(selected_ids):
            if sid not in wrong_stats:
                rejected_selected.append(sid)
            elif sid not in q_by_id:
                rejected_selected.append(sid)
        if rejected_selected:
            warnings.append(
                f"{len(rejected_selected)} câu đã chọn không thuộc phạm vi môn/bài học, "
                "chưa từng sai hoặc đã ngừng hoạt động nên bị loại khỏi phiên."
            )

    for qid, ws in wrong_stats.items():
        if qid not in q_by_id:
            continue
        if selected_ids and qid not in selected_ids:
            continue
        snap = compute_progress_snapshot_from_history(
            events_by_qid.get(qid, []), mp_map.get(qid), now=ref_now
        )
        is_mastered = snap["status"] == "MASTERED"
        if is_mastered and not include_mastered and not selected_ids:
            continue
        if criterion == "due" and mode == "mistakes_only" and not snap["is_due"] and not selected_ids:
            continue
        mistake_entries.append(
            {
                "question": q_by_id[qid],
                "wrong_count": ws["count"],
                "last_wrong_at": ws["last_wrong_at"],
                "is_due": snap["is_due"],
                "is_mastered": is_mastered,
                "status": snap["status"],
            }
        )

    # Sort mistakes pool according to criterion
    if criterion == "most_wrong":
        mistake_entries.sort(
            key=lambda e: (-e["wrong_count"], -(e["last_wrong_at"].timestamp() if e["last_wrong_at"] else 0), e["question"].id)
        )
    elif criterion == "recent":
        mistake_entries.sort(
            key=lambda e: (-(e["last_wrong_at"].timestamp() if e["last_wrong_at"] else 0), e["question"].id)
        )
    elif criterion == "random":
        shuffler = rng if rng is not None else random.Random()
        shuffler.shuffle(mistake_entries)
    else:  # "due" or "selected": prioritize due, not mastered, most wrong
        mistake_entries.sort(
            key=lambda e: (
                0 if e["is_due"] else 1,
                0 if not e["is_mastered"] else 1,
                -e["wrong_count"],
                e["question"].id,
            )
        )

    mistake_qs = [e["question"] for e in mistake_entries]

    if mode == "mistakes_only":
        return {
            "mistake": mistake_qs,
            "weak_topic": [],
            "challenge": [],
            "level_info": estimate_user_level_clean(user_id, subject_id, lesson_id=lesson_id),
            "warnings": warnings,
            "mistake_ids": {q.id for q in mistake_qs},
        }

    # Adaptive remediation: build strictly disjoint weak_topic & challenge pools
    level_info = estimate_user_level_clean(user_id, subject_id, lesson_id=lesson_id)
    user_level = float(level_info["level"])
    mistake_ids = {q.id for q in mistake_qs}
    all_mistake_ids = set(wrong_stats.keys())

    # Never put ANY question that has ever been wrong into weak_topic/challenge
    seed_qids = list(selected_ids & all_mistake_ids) if selected_ids else list(mistake_ids)
    weak_lesson_ids, weak_topic_names = _detect_weak_topics_and_lessons(
        user_id, subject_id, seed_qids=seed_qids
    )

    # Preload lesson links for all candidate questions
    all_qids = list(q_by_id.keys())
    ql_map = {}
    if all_qids:
        for qid, lid in db.session.execute(
            select(QuestionLesson.question_id, QuestionLesson.lesson_id).where(
                QuestionLesson.question_id.in_(all_qids)
            )
        ).all():
            ql_map.setdefault(qid, set()).add(lid)

    unseen_non_mistakes = [
        q for q in all_questions if q.id not in all_mistake_ids and q.id not in ever_answered_qids
    ]

    # Weak topic pool: new questions matching weak lessons/topics near user_level
    weak_candidates = []
    other_new = []
    for q in unseen_non_mistakes:
        q_lids = ql_map.get(q.id, set())
        q_topic = (q.topic or "").strip()
        is_weak_match = bool(q_lids & weak_lesson_ids) or (q_topic in weak_topic_names)
        if is_weak_match:
            weak_candidates.append(q)
        else:
            other_new.append(q)

    if not weak_candidates and other_new:
        # Fallback if no lesson/topic match exists
        weak_candidates = list(other_new)

    weak_candidates.sort(key=lambda q: (abs(float(q.difficulty) - user_level), q.id))

    # Challenge pool: strictly harder than user_level (within reasonable band, up to 10.0)
    # If user_level >= 10.0 or no harder questions exist, challenge pool is empty (shortfall).
    challenge_candidates = []
    if user_level < 10.0:
        for q in all_questions:
            if q.id in all_mistake_ids:
                continue
            diff = float(q.difficulty)
            if diff > user_level and diff <= min(10.0, user_level + 3.0):
                challenge_candidates.append(q)
        # Prefer unseen first, then closest difficulty above user_level
        challenge_candidates.sort(
            key=lambda q: (
                0 if q.id not in ever_answered_qids else 1,
                float(q.difficulty) - user_level,
                q.id,
            )
        )

    # Make weak_topic and challenge pools strictly disjoint for quota counting:
    # reserve challenge candidates first only if they aren't strictly needed in weak_topic
    weak_ids_set = {q.id for q in weak_candidates}
    challenge_disjoint = [q for q in challenge_candidates if q.id not in weak_ids_set]
    # If challenge_disjoint is empty but challenge_candidates has items shared with weak_candidates,
    # move the hardest unseen item(s) to challenge so quota counts accurately reflect availability.
    if not challenge_disjoint and challenge_candidates and len(weak_candidates) > 1:
        moved = challenge_candidates[0]
        weak_candidates = [q for q in weak_candidates if q.id != moved.id]
        challenge_disjoint = [moved]

    if selected_ids:
        warnings.append(
            "Chế độ Luyện thích ứng có thể bổ sung câu hỏi mới cùng chủ đề yếu và câu thử thách "
            "bên cạnh các câu sai đã chọn."
        )

    return {
        "mistake": mistake_qs,
        "weak_topic": weak_candidates,
        "challenge": challenge_disjoint,
        "level_info": level_info,
        "warnings": warnings,
        "mistake_ids": mistake_ids,
    }


def preview_remediation(user_id: int, body: dict, now=None, rng=None) -> dict:
    """Preview available candidates, quota split, and warnings without creating an Attempt."""
    config, subject = _normalize_config(body)
    pools = _build_candidate_pools(user_id, config, now=now, rng=rng)
    requested = config["count"]
    avail = {
        "mistake": len(pools["mistake"]),
        "weak_topic": len(pools["weak_topic"]),
        "challenge": len(pools["challenge"]),
    }

    if config["mode"] == "mistakes_only":
        base_quota = {"mistake": requested, "weak_topic": 0, "challenge": 0}
        planned = {"mistake": min(requested, avail["mistake"]), "weak_topic": 0, "challenge": 0}
    else:
        base_quota = compute_base_quotas(requested)
        planned = rebalance_quotas(base_quota, avail)

    total_planned = sum(planned.values())
    warnings = list(pools["warnings"])
    if total_planned == 0:
        warnings.append(
            "Không tìm thấy câu hỏi hợp lệ với bộ lọc hiện tại. "
            "Hãy đổi môn học, bài học, bỏ lọc chỉ câu đến hạn hoặc bật ôn duy trì câu đã thành thạo."
        )
    elif total_planned < requested:
        warnings.append(
            f"Bạn yêu cầu {requested} câu nhưng hiện chỉ có {total_planned} câu hợp lệ "
            f"(đã rút ngắn còn {total_planned} câu)."
        )

    return {
        "mode": config["mode"],
        "subject_id": subject.id,
        "subject_name": subject.name,
        "lesson_id": config["lesson_id"],
        "requested_count": requested,
        "available_total": total_planned,
        "can_start": total_planned > 0,
        "shortened": 0 < total_planned < requested,
        "level": pools["level_info"]["level"],
        "level_tier": pools["level_info"]["tier"],
        "base_quota": base_quota,
        "planned_quota": planned,
        "available_by_source": avail,
        "warnings": warnings,
    }


def start_remediation(user_id: int, body: dict, *, idempotency_key: str, now=None, rng=None):
    """Create (or return existing) RemediationSession keyed by (user_id, idempotency_key).

    Returns (session_dict, is_new, conflict_message).
    """
    clean_key = (idempotency_key or "").strip()
    if not clean_key or len(clean_key) > 128:
        raise ValueError("Thiếu hoặc sai định dạng idempotency_key (1–128 ký tự).")

    config, subject = _normalize_config(body)
    payload_hash = _canonical_payload_hash(config)

    # Check existing idempotency record
    existing = db.session.scalar(
        select(RemediationSession).where(
            RemediationSession.user_id == user_id,
            RemediationSession.idempotency_key == clean_key,
        )
    )
    if existing is not None:
        if existing.request_payload_hash != payload_hash:
            return None, False, "Idempotency key đã được dùng cho một yêu cầu cấu hình khác."
        return serialize_session_state(existing), False, None

    ref_now = ensure_utc(now or now_utc())
    pools = _build_candidate_pools(user_id, config, now=ref_now, rng=rng)
    requested = config["count"]
    avail = {
        "mistake": len(pools["mistake"]),
        "weak_topic": len(pools["weak_topic"]),
        "challenge": len(pools["challenge"]),
    }

    if config["mode"] == "mistakes_only":
        base_quota = {"mistake": requested, "weak_topic": 0, "challenge": 0}
        planned = {"mistake": min(requested, avail["mistake"]), "weak_topic": 0, "challenge": 0}
    else:
        base_quota = compute_base_quotas(requested)
        planned = rebalance_quotas(base_quota, avail)

    allocated_qs = []
    seen_qids = set()
    for src in ("mistake", "weak_topic", "challenge"):
        take = planned[src]
        count_taken = 0
        for q in pools[src]:
            if count_taken >= take:
                break
            if q.id in seen_qids:
                continue
            seen_qids.add(q.id)
            allocated_qs.append((q, src))
            count_taken += 1

    if not allocated_qs:
        raise LookupError(
            "Không có câu hỏi hợp lệ nào để bắt đầu phiên luyện tập. Hãy đổi bộ lọc."
        )

    actual_quota = {"mistake": 0, "weak_topic": 0, "challenge": 0}
    allocated_items = []
    for idx, (q, src) in enumerate(allocated_qs, start=1):
        actual_quota[src] += 1
        allocated_items.append(_make_question_snapshot(q, src, idx))

    container = get_or_create_remediation_assessment(subject)
    attempt = Attempt(
        user_id=user_id,
        assessment_id=container.id,
        total_questions=len(allocated_items),
        correct_answers=0,
        score=None,
        start_time=ref_now,
        status="in_progress",
    )
    db.session.add(attempt)
    db.session.flush()

    first_item = allocated_items[0]
    db.session.add(
        AttemptAnswer(
            attempt_id=attempt.id,
            question_id=first_item["question_id"],
            selected_option_id=None,
            is_correct=None,
        )
    )

    rem_sess = RemediationSession(
        attempt_id=attempt.id,
        user_id=user_id,
        subject_id=subject.id,
        mode=config["mode"],
        idempotency_key=clean_key,
        request_payload_hash=payload_hash,
        config_json=config,
        requested_count=requested,
        actual_count=len(allocated_items),
        quota_json={
            "base": base_quota,
            "planned": planned,
            "actual": actual_quota,
            "shortened": len(allocated_items) < requested,
            "warnings": pools["warnings"],
        },
        initial_level=pools["level_info"]["level"],
        current_level=pools["level_info"]["level"],
        current_question_id=first_item["question_id"],
        current_order=1,
        allocated_items_json=allocated_items,
        created_at=ref_now,
        updated_at=ref_now,
    )
    db.session.add(rem_sess)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        existing = db.session.scalar(
            select(RemediationSession).where(
                RemediationSession.user_id == user_id,
                RemediationSession.idempotency_key == clean_key,
            )
        )
        if existing is not None:
            if existing.request_payload_hash != payload_hash:
                return None, False, "Idempotency key đã được dùng cho một yêu cầu cấu hình khác."
            return serialize_session_state(existing), False, None
        raise

    return serialize_session_state(rem_sess), True, None


def _get_owned_session(session_id: int, user_id: int, *, for_update=False):
    stmt = select(RemediationSession).where(RemediationSession.id == session_id)
    if for_update:
        stmt = stmt.with_for_update()
    rem_sess = db.session.scalar(stmt)
    if rem_sess is None or rem_sess.user_id != user_id:
        return None
    return rem_sess


def serialize_session_state(rem_sess: RemediationSession) -> dict:
    attempt = db.session.get(Attempt, rem_sess.attempt_id)
    subject = db.session.get(Subject, rem_sess.subject_id)
    items = rem_sess.allocated_items_json or []

    answers = db.session.scalars(
        select(AttemptAnswer).where(AttemptAnswer.attempt_id == rem_sess.attempt_id)
    ).all()
    ans_by_qid = {a.question_id: a for a in answers}
    answered_count = sum(1 for a in answers if a.is_correct is not None)
    correct_count = sum(1 for a in answers if a.is_correct is True)

    current_q_payload = None
    if attempt and attempt.status == "in_progress" and rem_sess.current_question_id is not None:
        item = next(
            (it for it in items if it["question_id"] == rem_sess.current_question_id),
            None,
        )
        if item is not None:
            snap = item["snapshot"]
            current_q_payload = serialize_remediation_question(
                {
                    "question_id": item["question_id"],
                    "order_num": item["order_num"],
                    "source": item["source"],
                    "topic": snap.get("topic"),
                    "difficulty": snap["difficulty"],
                    "content": snap["content"],
                    "options": snap["options"],
                }
            )

    return {
        "session_id": rem_sess.id,
        "attempt_id": rem_sess.attempt_id,
        "subject_id": rem_sess.subject_id,
        "subject_name": subject.name if subject else "",
        "mode": rem_sess.mode,
        "status": attempt.status if attempt else "unknown",
        "completion_reason": rem_sess.completion_reason,
        "requested_count": rem_sess.requested_count,
        "actual_count": rem_sess.actual_count,
        "answered_count": answered_count,
        "correct_count": correct_count,
        "quota": rem_sess.quota_json,
        "initial_level": float(rem_sess.initial_level),
        "current_level": float(rem_sess.current_level),
        "level_tier": level_tier_label(rem_sess.current_level),
        "current_order": rem_sess.current_order,
        "current_question": current_q_payload,
        "is_completed": bool(attempt and attempt.status == "completed"),
        "is_abandoned": bool(attempt and attempt.status == "abandoned"),
        "last_answered_feedback": None,
        "results": rem_sess.results_json if (attempt and attempt.status == "completed") else None,
    }


def _finalize_remediation_locked(rem_sess: RemediationSession, attempt: Attempt, reason: str, now=None):
    """Finalize remediation session inside the caller's active transaction."""
    ref_now = ensure_utc(now or now_utc())
    if attempt.status == "completed" and rem_sess.results_json is not None:
        return rem_sess.results_json

    # Drop any unanswered placeholder row
    db.session.execute(
        delete(AttemptAnswer).where(
            AttemptAnswer.attempt_id == attempt.id,
            AttemptAnswer.is_correct.is_(None),
        )
    )
    db.session.flush()

    graded = db.session.scalars(
        select(AttemptAnswer).where(AttemptAnswer.attempt_id == attempt.id)
    ).all()
    answered_count = len(graded)
    correct_count = sum(1 for a in graded if a.is_correct is True)
    wrong_count = answered_count - correct_count
    unanswered_count = max(0, rem_sess.actual_count - answered_count)

    start_utc = ensure_utc(attempt.start_time)
    submit_utc = ref_now if ref_now >= start_utc else start_utc

    if answered_count == 0:
        attempt.total_questions = 0
        attempt.correct_answers = 0
        attempt.score = None
        attempt.status = "abandoned"
        attempt.submit_time = submit_utc
        rem_sess.completion_reason = "abandoned"
        rem_sess.current_question_id = None
        rem_sess.updated_at = ref_now
        db.session.flush()
        return None

    # Capture mastery status BEFORE applying progress to compute newly_mastered_in_session
    answered_qids = [a.question_id for a in graded]
    before_mastered = set(
        db.session.scalars(
            select(MistakeProgress.question_id).where(
                MistakeProgress.user_id == rem_sess.user_id,
                MistakeProgress.question_id.in_(answered_qids),
                MistakeProgress.mastered_at.is_not(None),
            )
        ).all()
    )

    score = round((correct_count / answered_count) * 100, 1)
    attempt.total_questions = answered_count
    attempt.correct_answers = correct_count
    attempt.score = score
    attempt.status = "completed"
    attempt.submit_time = submit_utc
    db.session.flush()

    # Apply mistake progress atomically (at most once via Attempt.progress_processed_at)
    apply_attempt_progress(attempt.id, commit=False)

    after_rows = db.session.scalars(
        select(MistakeProgress).where(
            MistakeProgress.user_id == rem_sess.user_id,
            MistakeProgress.question_id.in_(answered_qids),
        )
    ).all()
    after_mastered = {r.question_id for r in after_rows if r.mastered_at is not None}
    newly_mastered = len(after_mastered - before_mastered)
    still_needs_review = sum(
        1 for a in graded if a.question_id not in after_mastered and (
            (not a.is_correct) or any(r.question_id == a.question_id for r in after_rows)
        )
    )

    items_by_qid = {it["question_id"]: it for it in (rem_sess.allocated_items_json or [])}
    source_stats = {
        s: {"total": 0, "correct": 0, "wrong": 0}
        for s in ("mistake", "weak_topic", "challenge")
    }
    item_reviews = []
    for a in sorted(graded, key=lambda x: items_by_qid.get(x.question_id, {}).get("order_num", 999)):
        it = items_by_qid.get(a.question_id, {})
        src = it.get("source", "mistake")
        snap = it.get("snapshot", {})
        st = source_stats.setdefault(src, {"total": 0, "correct": 0, "wrong": 0})
        st["total"] += 1
        if a.is_correct:
            st["correct"] += 1
        else:
            st["wrong"] += 1
        item_reviews.append(
            {
                "question_id": a.question_id,
                "order_num": it.get("order_num"),
                "source": src,
                "topic": snap.get("topic"),
                "difficulty": snap.get("difficulty"),
                "content": snap.get("content", ""),
                "is_correct": bool(a.is_correct),
                "selected_option_id": a.selected_option_id,
                "correct_option_id": snap.get("correct_option_id"),
                "options": snap.get("options", []),
                "explanation": snap.get("explanation"),
            }
        )

    results = {
        "session_id": rem_sess.id,
        "attempt_id": attempt.id,
        "mode": rem_sess.mode,
        "subject_id": rem_sess.subject_id,
        "completion_reason": reason,
        "requested_count": rem_sess.requested_count,
        "planned_count": rem_sess.actual_count,
        "answered_count": answered_count,
        "correct_count": correct_count,
        "wrong_count": wrong_count,
        "unanswered_count": unanswered_count,
        "accuracy_percent": score,
        "newly_mastered_count": newly_mastered,
        "still_needs_review_count": still_needs_review,
        "initial_level": float(rem_sess.initial_level),
        "final_level": float(rem_sess.current_level),
        "level_tier": level_tier_label(rem_sess.current_level),
        "quota": rem_sess.quota_json,
        "source_breakdown": source_stats,
        "completed_at": submit_utc.isoformat(),
        "items": item_reviews,
    }
    rem_sess.results_json = results
    rem_sess.completion_reason = reason
    rem_sess.processed_at = ref_now
    rem_sess.current_question_id = None
    rem_sess.updated_at = ref_now
    db.session.flush()
    return results


def answer_remediation_question(session_id: int, user_id: int, question_id: int, selected_option_id: int, *, now=None):
    """Submit an answer for the current question in a remediation session.

    - Grades using the question snapshot stored when the session was created.
    - Idempotent retry of the EXACT SAME answer returns feedback without double-counting.
    - Changing an already finalized answer raises a ValueError flagged as conflict (409).
    - Automatically finalizes when the last allocated question is answered.
    """
    ref_now = ensure_utc(now or now_utc())
    rem_sess = _get_owned_session(session_id, user_id, for_update=True)
    if rem_sess is None:
        return None, 404, "Không tìm thấy phiên luyện tập."

    attempt = db.session.scalar(
        select(Attempt).where(Attempt.id == rem_sess.attempt_id).with_for_update()
    )
    if attempt is None:
        return None, 404, "Không tìm thấy lượt làm bài tương ứng."

    items = rem_sess.allocated_items_json or []
    item = next((it for it in items if it["question_id"] == question_id), None)
    if item is None:
        return None, 400, "Câu hỏi không thuộc phiên luyện tập này."

    ans_row = db.session.scalar(
        select(AttemptAnswer).where(
            AttemptAnswer.attempt_id == attempt.id,
            AttemptAnswer.question_id == question_id,
        )
    )
    if ans_row is None:
        return None, 400, "Câu hỏi này chưa được cấp hoặc không phải câu hiện tại."

    snap = item["snapshot"]
    opt_ids = {o["id"] for o in snap["options"]}
    if selected_option_id not in opt_ids:
        return None, 400, "Đáp án không thuộc câu hỏi này."

    # Idempotency check if already answered
    if ans_row.is_correct is not None:
        if ans_row.selected_option_id != selected_option_id:
            return None, 409, "Câu hỏi đã được chốt đáp án, không thể thay đổi."
        # Return idempotent feedback without modifying level or advancing
        next_q = None
        if attempt.status == "in_progress" and rem_sess.current_question_id is not None:
            nxt = next(
                (it for it in items if it["question_id"] == rem_sess.current_question_id),
                None,
            )
            if nxt is not None and nxt["question_id"] != question_id:
                ns = nxt["snapshot"]
                next_q = serialize_remediation_question(
                    {
                        "question_id": nxt["question_id"],
                        "order_num": nxt["order_num"],
                        "source": nxt["source"],
                        "topic": ns.get("topic"),
                        "difficulty": ns["difficulty"],
                        "content": ns["content"],
                        "options": ns["options"],
                    }
                )
        return {
            "idempotent_replay": True,
            "question_id": question_id,
            "selected_option_id": selected_option_id,
            "is_correct": bool(ans_row.is_correct),
            "correct_option_id": snap.get("correct_option_id"),
            "explanation": snap.get("explanation"),
            "current_level": float(rem_sess.current_level),
            "level_tier": level_tier_label(rem_sess.current_level),
            "session_completed": attempt.status == "completed",
            "next_question": next_q,
            "results": rem_sess.results_json if attempt.status == "completed" else None,
        }, 200, None

    if attempt.status != "in_progress":
        return None, 409, "Phiên luyện tập đã kết thúc."

    if rem_sess.current_question_id != question_id:
        return None, 400, "Chỉ có thể trả lời câu hỏi hiện tại của phiên."

    is_correct = selected_option_id == snap.get("correct_option_id")
    ans_row.selected_option_id = selected_option_id
    ans_row.is_correct = is_correct

    prev_level = float(rem_sess.current_level)
    new_level = update_adaptive_level(prev_level, float(snap["difficulty"]), is_correct)
    rem_sess.current_level = new_level
    rem_sess.updated_at = ref_now
    if is_correct:
        attempt.correct_answers = (attempt.correct_answers or 0) + 1
    db.session.flush()

    next_order = item["order_num"] + 1
    next_item = next((it for it in items if it["order_num"] == next_order), None)

    feedback = {
        "idempotent_replay": False,
        "question_id": question_id,
        "selected_option_id": selected_option_id,
        "is_correct": is_correct,
        "correct_option_id": snap.get("correct_option_id"),
        "explanation": snap.get("explanation"),
        "previous_level": prev_level,
        "current_level": new_level,
        "level_delta": round(new_level - prev_level, 2),
        "level_tier": level_tier_label(new_level),
    }

    if next_item is None:
        results = _finalize_remediation_locked(rem_sess, attempt, "target_reached", now=ref_now)
        db.session.commit()
        feedback["session_completed"] = True
        feedback["completion_reason"] = "target_reached"
        feedback["next_question"] = None
        feedback["results"] = results
        return feedback, 200, None

    db.session.add(
        AttemptAnswer(
            attempt_id=attempt.id,
            question_id=next_item["question_id"],
            selected_option_id=None,
            is_correct=None,
        )
    )
    rem_sess.current_question_id = next_item["question_id"]
    rem_sess.current_order = next_item["order_num"]
    db.session.commit()

    ns = next_item["snapshot"]
    feedback["session_completed"] = False
    feedback["answered_count"] = item["order_num"]
    feedback["next_question"] = serialize_remediation_question(
        {
            "question_id": next_item["question_id"],
            "order_num": next_item["order_num"],
            "source": next_item["source"],
            "topic": ns.get("topic"),
            "difficulty": ns["difficulty"],
            "content": ns["content"],
            "options": ns["options"],
        }
    )
    return feedback, 200, None


def finish_remediation_session(session_id: int, user_id: int, *, abandon=False, now=None):
    """Finish early (>= 1 answered) or abandon a remediation session."""
    ref_now = ensure_utc(now or now_utc())
    rem_sess = _get_owned_session(session_id, user_id, for_update=True)
    if rem_sess is None:
        return None, 404, "Không tìm thấy phiên luyện tập."

    attempt = db.session.scalar(
        select(Attempt).where(Attempt.id == rem_sess.attempt_id).with_for_update()
    )
    if attempt is None:
        return None, 404, "Không tìm thấy lượt làm bài."

    if attempt.status == "completed":
        return {"session_completed": True, "abandoned": False, "results": rem_sess.results_json}, 200, None
    if attempt.status == "abandoned":
        return {"session_completed": False, "abandoned": True, "results": None}, 200, None

    if abandon:
        db.session.execute(
            delete(AttemptAnswer).where(
                AttemptAnswer.attempt_id == attempt.id,
                AttemptAnswer.is_correct.is_(None),
            )
        )
        attempt.status = "abandoned"
        start_utc = ensure_utc(attempt.start_time)
        attempt.submit_time = ref_now if ref_now >= start_utc else start_utc
        rem_sess.completion_reason = "abandoned"
        rem_sess.current_question_id = None
        rem_sess.updated_at = ref_now
        db.session.commit()
        return {"session_completed": False, "abandoned": True, "results": None}, 200, None

    results = _finalize_remediation_locked(rem_sess, attempt, "early_finish", now=ref_now)
    db.session.commit()
    if results is None:
        return {"session_completed": False, "abandoned": True, "results": None}, 200, None
    return {"session_completed": True, "abandoned": False, "results": results}, 200, None


def get_remediation_results(session_id: int, user_id: int):
    rem_sess = _get_owned_session(session_id, user_id)
    if rem_sess is None:
        return None, 404, "Không tìm thấy phiên luyện tập."
    attempt = db.session.get(Attempt, rem_sess.attempt_id)
    if attempt is None or attempt.status != "completed":
        return None, 409, "Phiên luyện tập chưa hoàn thành."
    return rem_sess.results_json, 200, None
