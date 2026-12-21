"""Shared Sprint 3 engine: adaptive practice, assessment resources, and LearningRule recommendations."""
import re
import unicodedata

from flask import url_for
from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import selectinload

from app.extensions import db
from app.models import (
    Assessment,
    AssessmentQuestion,
    Attempt,
    AttemptAnswer,
    LearningRule,
    Lesson,
    LessonMaterial,
    Material,
    Question,
    QuestionLesson,
    Subject,
)

ADAPTIVE_MARKER = "__ADAPTIVE_ENGINE__"
ASSESSMENT_TOPIC_PREFIX = "__assessment_topic__:"
ASSESSMENT_LESSON_PREFIX = "__assessment_lesson__:"
ASSESSMENT_MATERIAL_PREFIX = "__assessment_material__:"


def _fold_text(value):
    if value is None:
        return ""
    s = unicodedata.normalize("NFD", str(value).strip().lower())
    return "".join(ch for ch in s if unicodedata.category(ch) != "Mn")


def is_internal_assessment_rule_expr():
    return LearningRule.trigger_condition.like("__assessment_%")


def level_tier_label(level):
    val = float(level)
    if val <= 3.5:
        return "Cơ bản"
    if val <= 6.5:
        return "Trung bình"
    if val <= 8.5:
        return "Khá"
    return "Nâng cao"


def update_adaptive_level(current_level, question_difficulty, is_correct):
    cur = float(current_level)
    diff = float(question_difficulty)
    if is_correct:
        step = min(1.0, max(0.4, 0.6 + max(0.0, (diff - cur) * 0.15)))
        return min(10.0, round(cur + step, 2))
    step = min(1.0, max(0.4, 0.6 + max(0.0, (cur - diff) * 0.15)))
    return max(1.0, round(cur - step, 2))


def is_usable_question(question):
    if question is None or not question.is_active:
        return False
    opts = list(question.options or [])
    return len(opts) == 4 and sum(1 for o in opts if o.is_correct) == 1


def estimate_user_level(user_id, subject_id, lesson_id=None, topic=None):
    from app.notebook.constants import REMEDIATION_MARKER

    stmt = (
        select(AttemptAnswer, Question.difficulty)
        .join(Attempt, Attempt.id == AttemptAnswer.attempt_id)
        .join(Assessment, Assessment.id == Attempt.assessment_id)
        .join(Question, Question.id == AttemptAnswer.question_id)
        .where(
            Attempt.user_id == user_id,
            Attempt.status == "completed",
            Question.subject_id == subject_id,
            AttemptAnswer.selected_option_id.is_not(None),
            AttemptAnswer.is_correct.is_not(None),
            or_(
                Assessment.description.is_(None),
                Assessment.description != REMEDIATION_MARKER,
            ),
        )
    )
    if lesson_id is not None:
        stmt = stmt.where(
            Question.id.in_(
                select(QuestionLesson.question_id).where(QuestionLesson.lesson_id == lesson_id)
            )
        )
    if topic:
        stmt = stmt.where(Question.topic == topic)

    rows = db.session.execute(stmt.order_by(AttemptAnswer.id.desc()).limit(30)).all()
    rows = list(reversed(rows))

    level = 5.0
    for ans, q_diff in rows:
        level = update_adaptive_level(level, float(q_diff), bool(ans.is_correct))

    return {
        "level": round(level, 2),
        "tier": level_tier_label(level),
        "answered_count": len(rows),
    }


def get_or_create_adaptive_assessment(subject):
    existing = db.session.scalar(
        select(Assessment).where(
            Assessment.subject_id == subject.id,
            Assessment.description == ADAPTIVE_MARKER,
        )
    )
    if existing is not None:
        return existing

    container = Assessment(
        subject_id=subject.id,
        title=f"Luyện tập thích ứng - {subject.name}",
        description=ADAPTIVE_MARKER,
        type="practice",
        duration_minutes=60,
        pass_score=50,
        created_by=None,
        is_active=False,
    )
    db.session.add(container)
    db.session.flush()
    return container


def select_next_adaptive_question(subject_id, current_level, excluded_ids=None, lesson_id=None, topic=None):
    excluded = set(excluded_ids or ())
    stmt = (
        select(Question)
        .options(selectinload(Question.options))
        .where(Question.subject_id == subject_id, Question.is_active.is_(True))
    )
    if lesson_id is not None:
        stmt = stmt.where(
            Question.id.in_(
                select(QuestionLesson.question_id).where(QuestionLesson.lesson_id == lesson_id)
            )
        )
    if topic:
        stmt = stmt.where(Question.topic == topic)
    if excluded:
        stmt = stmt.where(~Question.id.in_(excluded))

    candidates = [q for q in db.session.scalars(stmt).all() if is_usable_question(q)]
    if not candidates:
        return None, False

    cur = float(current_level)
    candidates.sort(key=lambda q: (abs(float(q.difficulty) - cur), q.id))
    chosen = candidates[0]
    fallback_used = abs(float(chosen.difficulty) - cur) > 1.5
    return chosen, fallback_used


def sync_assessment_links(assessment, topic=None, lesson_ids=None, material_ids=None):
    if topic is not None:
        db.session.execute(
            delete(LearningRule).where(
                LearningRule.trigger_condition == f"{ASSESSMENT_TOPIC_PREFIX}{assessment.id}"
            )
        )
        clean_topic = str(topic).strip()
        if clean_topic:
            db.session.add(
                LearningRule(
                    subject_id=assessment.subject_id,
                    trigger_condition=f"{ASSESSMENT_TOPIC_PREFIX}{assessment.id}",
                    recommended_action=clean_topic[:200],
                    target_material_id=None,
                )
            )

    if lesson_ids is not None:
        unique_lids = []
        seen = set()
        for raw_lid in lesson_ids:
            lid = int(raw_lid)
            if lid not in seen:
                seen.add(lid)
                unique_lids.append(lid)
        lessons = (
            db.session.scalars(select(Lesson).where(Lesson.id.in_(unique_lids))).all()
            if unique_lids
            else []
        )
        lesson_map = {l.id: l for l in lessons}
        if len(lesson_map) != len(unique_lids):
            raise ValueError("Một hoặc nhiều bài học liên kết không tồn tại.")
        for lid in unique_lids:
            if lesson_map[lid].subject_id != assessment.subject_id:
                raise ValueError("Bài học liên kết phải thuộc cùng môn học với đề thi.")
        db.session.execute(
            delete(LearningRule).where(
                LearningRule.trigger_condition.like(f"{ASSESSMENT_LESSON_PREFIX}{assessment.id}:%")
            )
        )
        for lid in unique_lids:
            db.session.add(
                LearningRule(
                    subject_id=assessment.subject_id,
                    trigger_condition=f"{ASSESSMENT_LESSON_PREFIX}{assessment.id}:{lid}",
                    recommended_action=lesson_map[lid].code,
                    target_material_id=None,
                )
            )

    if material_ids is not None:
        unique_mids = []
        seen = set()
        for raw_mid in material_ids:
            mid = int(raw_mid)
            if mid not in seen:
                seen.add(mid)
                unique_mids.append(mid)
        materials = (
            db.session.scalars(select(Material).where(Material.id.in_(unique_mids))).all()
            if unique_mids
            else []
        )
        mat_map = {m.id: m for m in materials}
        if len(mat_map) != len(unique_mids):
            raise ValueError("Một hoặc nhiều tài liệu bổ trợ không tồn tại.")
        for mid in unique_mids:
            if mat_map[mid].subject_id != assessment.subject_id:
                raise ValueError("Tài liệu bổ trợ phải thuộc cùng môn học với đề thi.")
        db.session.execute(
            delete(LearningRule).where(
                LearningRule.trigger_condition == f"{ASSESSMENT_MATERIAL_PREFIX}{assessment.id}"
            )
        )
        for mid in unique_mids:
            db.session.add(
                LearningRule(
                    subject_id=assessment.subject_id,
                    trigger_condition=f"{ASSESSMENT_MATERIAL_PREFIX}{assessment.id}",
                    recommended_action="Tài liệu ôn tập đi kèm",
                    target_material_id=mid,
                )
            )


def get_assessment_links_batch(assessment_ids, active_only=True):
    ids = [int(aid) for aid in assessment_ids]
    result = {
        aid: {
            "topic": None,
            "explicit_topic": None,
            "lesson_ids": [],
            "lessons": [],
            "material_ids": [],
            "materials": [],
            "related_topics": [],
        }
        for aid in ids
    }
    if not ids:
        return result

    assessments = db.session.scalars(
        select(Assessment).options(selectinload(Assessment.subject)).where(Assessment.id.in_(ids))
    ).all()
    assess_map = {a.id: a for a in assessments}
    subject_ids = {a.subject_id for a in assessments}
    if not subject_ids:
        return result

    # Load internal assessment LearningRules across relevant subjects
    internal_rules = db.session.scalars(
        select(LearningRule).where(
            LearningRule.subject_id.in_(subject_ids),
            is_internal_assessment_rule_expr(),
        ).order_by(LearningRule.id.asc())
    ).all()

    explicit_lids_by_assess = {aid: [] for aid in ids}
    explicit_mids_by_assess = {aid: [] for aid in ids}
    all_lid_candidates = set()
    all_mid_candidates = set()

    for rule in internal_rules:
        tc = rule.trigger_condition or ""
        if tc.startswith(ASSESSMENT_TOPIC_PREFIX):
            try:
                aid = int(tc[len(ASSESSMENT_TOPIC_PREFIX):])
            except ValueError:
                continue
            if aid in result:
                result[aid]["explicit_topic"] = rule.recommended_action
                result[aid]["topic"] = rule.recommended_action
        elif tc.startswith(ASSESSMENT_LESSON_PREFIX):
            rest = tc[len(ASSESSMENT_LESSON_PREFIX):]
            parts = rest.split(":", 1)
            if len(parts) == 2:
                try:
                    aid, lid = int(parts[0]), int(parts[1])
                except ValueError:
                    continue
                if aid in result and lid not in explicit_lids_by_assess[aid]:
                    explicit_lids_by_assess[aid].append(lid)
                    all_lid_candidates.add(lid)
        elif tc.startswith(ASSESSMENT_MATERIAL_PREFIX):
            try:
                aid = int(tc[len(ASSESSMENT_MATERIAL_PREFIX):])
            except ValueError:
                continue
            if aid in result and rule.target_material_id:
                mid = rule.target_material_id
                if mid not in explicit_mids_by_assess[aid]:
                    explicit_mids_by_assess[aid].append(mid)
                    all_mid_candidates.add(mid)

    # Derive topics/lessons from assessment questions
    aq_rows = db.session.execute(
        select(AssessmentQuestion.assessment_id, Question.id, Question.topic)
        .join(Question, Question.id == AssessmentQuestion.question_id)
        .where(AssessmentQuestion.assessment_id.in_(ids))
        .order_by(AssessmentQuestion.order_num.asc())
    ).all()
    derived_topics_by_assess = {aid: [] for aid in ids}
    qids_by_assess = {aid: [] for aid in ids}
    all_qids = set()
    for row in aq_rows:
        qids_by_assess[row.assessment_id].append(row.id)
        all_qids.add(row.id)
        if row.topic and row.topic.strip():
            t = row.topic.strip()
            if t not in derived_topics_by_assess[row.assessment_id]:
                derived_topics_by_assess[row.assessment_id].append(t)

    q_lesson_map = {}
    if all_qids:
        for row in db.session.execute(
            select(QuestionLesson.question_id, QuestionLesson.lesson_id).where(
                QuestionLesson.question_id.in_(all_qids)
            )
        ).all():
            q_lesson_map.setdefault(row.question_id, []).append(row.lesson_id)
            all_lid_candidates.add(row.lesson_id)

    # Load all candidate materials
    mat_map = {}
    if all_mid_candidates:
        mat_stmt = (
            select(Material)
            .join(Subject, Subject.id == Material.subject_id)
            .options(selectinload(Material.subject))
            .where(Material.id.in_(all_mid_candidates))
        )
        if active_only:
            mat_stmt = mat_stmt.where(Material.is_active.is_(True), Subject.is_active.is_(True))
        mat_map = {m.id: m for m in db.session.scalars(mat_stmt).all()}

    # Load published/all lessons in relevant subjects for lesson links & related topics
    lesson_stmt = (
        select(Lesson)
        .join(Subject, Subject.id == Lesson.subject_id)
        .where(Lesson.subject_id.in_(subject_ids))
    )
    if active_only:
        lesson_stmt = lesson_stmt.where(Lesson.status == "published", Subject.is_active.is_(True))
    lessons_all = db.session.scalars(
        lesson_stmt.order_by(Lesson.order_num.asc(), Lesson.id.asc())
    ).all()
    lesson_by_id = {l.id: l for l in lessons_all}
    lessons_by_subject = {}
    for l in lessons_all:
        lessons_by_subject.setdefault(l.subject_id, []).append(l)

    # Distinct active question topics per subject for related topics
    q_topics_rows = db.session.execute(
        select(Question.subject_id, Question.topic)
        .where(
            Question.subject_id.in_(subject_ids),
            Question.is_active.is_(True),
            Question.topic.is_not(None),
        )
        .distinct()
    ).all()
    topics_by_subject = {}
    for sid, topic_val in q_topics_rows:
        t = (topic_val or "").strip()
        if t:
            topics_by_subject.setdefault(sid, set()).add(t)

    for aid in ids:
        assess = assess_map.get(aid)
        if not assess:
            continue
        if result[aid]["topic"] is None and derived_topics_by_assess[aid]:
            result[aid]["topic"] = derived_topics_by_assess[aid][0]

        linked_lids = list(explicit_lids_by_assess[aid])
        if not linked_lids:
            for qid in qids_by_assess[aid]:
                for lid in q_lesson_map.get(qid, []):
                    if lid not in linked_lids:
                        linked_lids.append(lid)

        valid_lessons = [lesson_by_id[lid] for lid in linked_lids if lid in lesson_by_id]
        result[aid]["lesson_ids"] = [l.id for l in valid_lessons]
        result[aid]["lessons"] = [
            {"id": l.id, "code": l.code, "title": l.title} for l in valid_lessons
        ]

        valid_mats = [
            mat_map[mid]
            for mid in explicit_mids_by_assess[aid]
            if mid in mat_map and mat_map[mid].subject_id == assess.subject_id
        ]
        result[aid]["material_ids"] = [m.id for m in valid_mats]
        result[aid]["materials"] = [
            {
                "id": m.id,
                "title": m.title,
                "description": m.description,
                "difficulty": float(m.difficulty),
                "reading_url": url_for("library.reading_page", id=m.id),
                "file_endpoint": url_for("library.material_file", material_id=m.id),
            }
            for m in valid_mats
        ]

        # Build related topics list (linked lessons + other lessons in subject + question topics)
        related = []
        seen_rel = set()
        for l in valid_lessons:
            key = ("lesson", l.id)
            if key not in seen_rel:
                seen_rel.add(key)
                related.append({
                    "type": "lesson",
                    "id": l.id,
                    "subject_id": assess.subject_id,
                    "code": l.code,
                    "title": l.title,
                    "filter_url": url_for("library.learner_page") + f"?lesson_id={l.id}#courses",
                })
        for l in lessons_by_subject.get(assess.subject_id, []):
            if len(related) >= 6:
                break
            key = ("lesson", l.id)
            if key not in seen_rel:
                seen_rel.add(key)
                related.append({
                    "type": "lesson",
                    "id": l.id,
                    "subject_id": assess.subject_id,
                    "code": l.code,
                    "title": l.title,
                    "filter_url": url_for("library.learner_page") + f"?lesson_id={l.id}#courses",
                })
        for t_name in sorted(topics_by_subject.get(assess.subject_id, set())):
            if len(related) >= 8:
                break
            key = ("topic", _fold_text(t_name))
            if key not in seen_rel:
                seen_rel.add(key)
                related.append({
                    "type": "topic",
                    "id": None,
                    "subject_id": assess.subject_id,
                    "code": t_name,
                    "title": t_name,
                    "filter_url": url_for("library.practice_page", subject_id=assess.subject_id, topic=t_name),
                })
        result[aid]["related_topics"] = related

    return result


def parse_learning_rule_condition(cond_str):
    raw = (cond_str or "").strip()
    lower = raw.lower()

    if lower.startswith("score_below:"):
        try:
            val = float(raw.split(":", 1)[1].strip())
        except ValueError:
            val = 60.0
        return {"kind": "score_below", "threshold": val}

    m_score = re.match(r"^score\s*<\s*(\d+(?:\.\d+)?)$", lower)
    if m_score:
        return {"kind": "score_below", "threshold": float(m_score.group(1))}

    m_topic_lt = re.match(r"^topic:(.+?)\s*<\s*(\d+(?:\.\d+)?)$", raw, flags=re.IGNORECASE)
    if m_topic_lt:
        return {
            "kind": "topic",
            "topic": m_topic_lt.group(1).strip(),
            "max_accuracy": float(m_topic_lt.group(2)),
        }

    m_lesson_lt = re.match(r"^lesson:(\d+)\s*<\s*(\d+(?:\.\d+)?)$", raw, flags=re.IGNORECASE)
    if m_lesson_lt:
        return {
            "kind": "lesson",
            "lesson_id": int(m_lesson_lt.group(1)),
            "max_accuracy": float(m_lesson_lt.group(2)),
        }

    parts = [p.strip() for p in raw.split("|") if p.strip()]
    max_acc = 70.0
    parsed_kind = None
    parsed_val = None
    for part in parts:
        pl = part.lower()
        if pl.startswith("max_accuracy:"):
            try:
                max_acc = float(part.split(":", 1)[1].strip())
            except ValueError:
                pass
        elif pl.startswith("topic:"):
            parsed_kind = "topic"
            parsed_val = part.split(":", 1)[1].strip()
        elif pl.startswith("lesson:"):
            try:
                parsed_kind = "lesson"
                parsed_val = int(part.split(":", 1)[1].strip())
            except ValueError:
                pass

    if parsed_kind == "topic" and parsed_val:
        return {"kind": "topic", "topic": parsed_val, "max_accuracy": max_acc}
    if parsed_kind == "lesson" and parsed_val is not None:
        return {"kind": "lesson", "lesson_id": parsed_val, "max_accuracy": max_acc}

    return {"kind": "topic", "topic": raw, "max_accuracy": max_acc}


def analyze_attempt_recommendations(attempt, assessment):
    answers = db.session.scalars(
        select(AttemptAnswer).where(AttemptAnswer.attempt_id == attempt.id)
    ).all()

    q_ids = [ans.question_id for ans in answers]
    if not q_ids and assessment is not None:
        q_ids = [aq.question_id for aq in assessment.assessment_questions]

    q_map = {}
    q_lessons_map = {}
    lesson_map = {}
    if q_ids:
        questions = db.session.scalars(
            select(Question).where(Question.id.in_(q_ids))
        ).all()
        q_map = {q.id: q for q in questions}
        ql_rows = db.session.execute(
            select(QuestionLesson.question_id, Lesson)
            .join(Lesson, Lesson.id == QuestionLesson.lesson_id)
            .where(QuestionLesson.question_id.in_(q_ids))
        ).all()
        for qid, lesson_obj in ql_rows:
            q_lessons_map.setdefault(qid, []).append(lesson_obj)
            lesson_map[lesson_obj.id] = lesson_obj

    ans_by_qid = {ans.question_id: ans for ans in answers}
    buckets = {}
    lesson_stats = {}

    for qid in q_ids:
        q = q_map.get(qid)
        if q is None:
            continue
        q_lessons = q_lessons_map.get(qid, [])
        primary_lesson = q_lessons[0] if q_lessons else None
        topic_name = q.topic.strip() if q.topic and q.topic.strip() else (
            primary_lesson.title if primary_lesson else "Kiến thức chung"
        )
        key = topic_name
        if key not in buckets:
            buckets[key] = {
                "key": key,
                "topic": q.topic.strip() if q.topic and q.topic.strip() else None,
                "label": topic_name,
                "lesson_id": primary_lesson.id if primary_lesson else None,
                "lesson_code": primary_lesson.code if primary_lesson else None,
                "lesson_title": primary_lesson.title if primary_lesson else None,
                "total": 0,
                "correct": 0,
                "wrong": 0,
                "unanswered": 0,
                "difficulties": [],
            }
        b = buckets[key]
        b["total"] += 1
        b["difficulties"].append(float(q.difficulty))

        ans = ans_by_qid.get(qid)
        is_unans = ans is None or ans.selected_option_id is None
        is_corr = bool(ans.is_correct) if ans is not None else False
        if is_unans:
            b["unanswered"] += 1
        elif is_corr:
            b["correct"] += 1
        else:
            b["wrong"] += 1

        for l_obj in q_lessons:
            ls = lesson_stats.setdefault(l_obj.id, {"lesson": l_obj, "total": 0, "correct": 0})
            ls["total"] += 1
            if is_corr:
                ls["correct"] += 1

    topic_breakdown = []
    for b in buckets.values():
        acc = round((b["correct"] / b["total"]) * 100, 1) if b["total"] > 0 else 0.0
        avg_diff = round(sum(b["difficulties"]) / len(b["difficulties"]), 1) if b["difficulties"] else 5.5
        topic_breakdown.append({
            "key": b["key"],
            "topic": b["topic"],
            "label": b["label"],
            "lesson_id": b["lesson_id"],
            "lesson_code": b["lesson_code"],
            "lesson_title": b["lesson_title"],
            "total": b["total"],
            "correct": b["correct"],
            "wrong": b["wrong"],
            "unanswered": b["unanswered"],
            "accuracy": acc,
            "avg_difficulty": avg_diff,
        })
    topic_breakdown.sort(key=lambda item: (item["accuracy"], -item["wrong"], item["label"]))

    weak_topics = [
        t for t in topic_breakdown if t["accuracy"] < 70.0 or t["wrong"] > 0 or t["unanswered"] > 0
    ]

    # Evaluate pedagogical LearningRules
    rules = db.session.scalars(
        select(LearningRule)
        .where(
            LearningRule.subject_id == assessment.subject_id,
            ~is_internal_assessment_rule_expr(),
        )
        .order_by(LearningRule.id.asc())
    ).all()

    triggered_rules = []
    attempt_score = float(attempt.score) if attempt.score is not None else 0.0
    for rule in rules:
        cond = parse_learning_rule_condition(rule.trigger_condition)
        matched = False
        if cond["kind"] == "score_below":
            if attempt.status == "completed" and attempt_score < cond["threshold"]:
                matched = True
        elif cond["kind"] == "lesson":
            ls = lesson_stats.get(cond["lesson_id"])
            if ls and ls["total"] > 0:
                l_acc = (ls["correct"] / ls["total"]) * 100.0
                if l_acc < cond["max_accuracy"]:
                    matched = True
        elif cond["kind"] == "topic":
            needle = _fold_text(cond["topic"])
            for t in topic_breakdown:
                hay = _fold_text(t["topic"] or t["label"])
                if needle and (needle in hay or hay in needle):
                    if t["accuracy"] < cond["max_accuracy"]:
                        matched = True
                        break
        if matched:
            triggered_rules.append(rule)

    if not weak_topics and attempt_score >= 100.0 and not triggered_rules:
        return {
            "needs_review": False,
            "has_matching_content": False,
            "status_code": "no_review_needed",
            "message": "Xuất sắc! Bạn đã hoàn thành chính xác toàn bộ câu hỏi và chưa cần ôn tập bổ sung. Bạn có thể thử sức với Luyện tập thích ứng để nâng cao trình độ.",
            "topic_breakdown": topic_breakdown,
            "weak_topics": [],
            "triggered_rules": [],
            "recommended_materials": [],
            "recommended_assessments": [],
            "adaptive_suggestions": [],
        }

    level_info = estimate_user_level(attempt.user_id, assessment.subject_id)
    target_diff = level_info["level"]

    # Fetch all active materials in this subject (only if Subject itself is active)
    active_materials = db.session.scalars(
        select(Material)
        .join(Subject, Subject.id == Material.subject_id)
        .where(
            Material.subject_id == assessment.subject_id,
            Material.is_active.is_(True),
            Subject.is_active.is_(True),
        )
    ).all()
    active_mat_map = {m.id: m for m in active_materials}

    rec_materials = []
    seen_mids = set()

    def _add_material(mat, reason):
        if mat is None or mat.id not in active_mat_map or mat.id in seen_mids:
            return
        seen_mids.add(mat.id)
        rec_materials.append({
            "id": mat.id,
            "title": mat.title,
            "description": mat.description,
            "difficulty": float(mat.difficulty),
            "reason": reason,
            "reading_url": url_for("library.reading_page", id=mat.id),
        })

    # 1. Explicit LearningRule target materials
    for rule in triggered_rules:
        if rule.target_material_id and rule.target_material_id in active_mat_map:
            _add_material(active_mat_map[rule.target_material_id], rule.recommended_action)

    # 2. Supplementary materials attached to this assessment
    assess_links = get_assessment_links_batch([assessment.id], active_only=True).get(assessment.id, {})
    for m_info in assess_links.get("materials", []):
        if m_info["id"] in active_mat_map:
            _add_material(
                active_mat_map[m_info["id"]],
                f"Tài liệu ôn tập bổ trợ cho đề '{assessment.title}'",
            )

    # 3. Materials linked to weak lessons or matching weak topic text
    weak_lesson_ids = {t["lesson_id"] for t in weak_topics if t["lesson_id"] is not None}
    if weak_lesson_ids and active_materials:
        lm_rows = db.session.execute(
            select(LessonMaterial.material_id, LessonMaterial.lesson_id).where(
                LessonMaterial.lesson_id.in_(weak_lesson_ids),
                LessonMaterial.material_id.in_(list(active_mat_map.keys())),
            )
        ).all()
        for mid, lid in lm_rows:
            l_obj = lesson_map.get(lid)
            l_label = f"{l_obj.code}: {l_obj.title}" if l_obj else "chủ đề yếu"
            _add_material(
                active_mat_map[mid],
                f"Tài liệu trực tiếp của bài học cần củng cố ({l_label})",
            )

    if weak_topics and active_materials:
        weak_folds = [(_fold_text(t["topic"] or t["label"]), t) for t in weak_topics]
        scored_mats = []
        for mat in active_materials:
            if mat.id in seen_mids:
                continue
            hay = _fold_text(f"{mat.title} {mat.description or ''}")
            matched_t = next((t for wf, t in weak_folds if wf and wf in hay), None)
            if matched_t:
                scored_mats.append((abs(float(mat.difficulty) - target_diff), mat, matched_t))
        scored_mats.sort(key=lambda item: (item[0], item[1].id))
        for _, mat, matched_t in scored_mats[:4]:
            _add_material(
                mat,
                f"Phù hợp chủ đề '{matched_t['label']}' (bạn đạt {matched_t['accuracy']}%) · Độ khó {float(mat.difficulty)}/10",
            )

    # 4. Closest-difficulty subject material fallback if still empty and active materials exist
    if not rec_materials and active_materials:
        sorted_fallback = sorted(
            active_materials, key=lambda m: (abs(float(m.difficulty) - target_diff), m.id)
        )
        top_weak = weak_topics[0]["label"] if weak_topics else assessment.subject.name
        for mat in sorted_fallback[:2]:
            _add_material(
                mat,
                f"Tài liệu ôn tập môn học phù hợp trình độ {target_diff}/10 để củng cố '{top_weak}'",
            )

    # Recommended practice/quiz assessments in the same active subject
    rec_assessments = []
    candidate_assessments = db.session.scalars(
        select(Assessment)
        .join(Subject, Subject.id == Assessment.subject_id)
        .where(
            Assessment.subject_id == assessment.subject_id,
            Assessment.is_active.is_(True),
            Subject.is_active.is_(True),
            Assessment.id != assessment.id,
            or_(Assessment.description.is_(None), Assessment.description != ADAPTIVE_MARKER),
            Assessment.type.in_(("practice", "quiz")),
        )
        .order_by(Assessment.id.asc())
    ).all()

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
        cand_links = get_assessment_links_batch(cand_ids, active_only=True)
        for cand in candidate_assessments:
            if q_counts.get(cand.id, 0) <= 0:
                continue
            c_info = cand_links.get(cand.id, {})
            overlap_lesson = set(c_info.get("lesson_ids", [])) & weak_lesson_ids
            reason = (
                "Đề luyện tập trùng chủ đề bạn còn yếu trong bài vừa làm"
                if overlap_lesson
                else f"Bài {cand.type} cùng môn để kiểm tra lại kiến thức"
            )
            rec_assessments.append({
                "id": cand.id,
                "title": cand.title,
                "type": cand.type,
                "question_count": q_counts.get(cand.id, 0),
                "duration_minutes": cand.duration_minutes,
                "reason": reason,
                "quiz_url": url_for("library.quiz_page", id=cand.id),
            })
            if len(rec_assessments) >= 3:
                break

    # Adaptive practice shortcuts for weak topics (where usable questions exist)
    adaptive_suggestions = []
    seen_adaptive_keys = set()
    for t in weak_topics:
        k = (t["topic"], t["lesson_id"])
        if k in seen_adaptive_keys:
            continue
        q_check, _ = select_next_adaptive_question(
            assessment.subject_id,
            target_diff,
            excluded_ids=set(),
            lesson_id=t["lesson_id"],
            topic=t["topic"],
        )
        if q_check is not None:
            seen_adaptive_keys.add(k)
            params = {"subject_id": assessment.subject_id}
            if t["topic"]:
                params["topic"] = t["topic"]
            if t["lesson_id"]:
                params["lesson_id"] = t["lesson_id"]
            adaptive_suggestions.append({
                "subject_id": assessment.subject_id,
                "topic": t["topic"],
                "lesson_id": t["lesson_id"],
                "label": t["label"],
                "accuracy": t["accuracy"],
                "target_level": target_diff,
                "practice_url": url_for("library.practice_page", **params),
                "reason": f"Đạt {t['accuracy']}% ở '{t['label']}' — Luyện tập thích ứng từ mức độ khó {target_diff}/10",
            })
        if len(adaptive_suggestions) >= 3:
            break

    has_matching_content = bool(rec_materials or rec_assessments)
    rule_notices = [
        {"condition": r.trigger_condition, "action": r.recommended_action}
        for r in triggered_rules
    ]
    if has_matching_content:
        status_code = "recommendations_ready"
        message = f"Hệ thống đề xuất {len(rec_materials)} tài liệu và {len(rec_assessments)} bài luyện tập phù hợp để cải thiện các chủ đề còn yếu."
    else:
        status_code = "no_matching_content"
        message = "Hệ thống đã nhận diện các chủ đề bạn cần củng cố, nhưng hiện chưa có tài liệu hoặc đề luyện tập bổ sung khả dụng cho môn học này."

    return {
        "needs_review": True,
        "has_matching_content": has_matching_content,
        "status_code": status_code,
        "message": message,
        "current_level": target_diff,
        "level_tier": level_info["tier"],
        "topic_breakdown": topic_breakdown,
        "weak_topics": weak_topics,
        "triggered_rules": rule_notices,
        "recommended_materials": rec_materials,
        "recommended_assessments": rec_assessments,
        "adaptive_suggestions": adaptive_suggestions,
    }
