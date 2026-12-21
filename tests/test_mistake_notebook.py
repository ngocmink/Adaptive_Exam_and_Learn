"""Automated tests for Smart Mistake Notebook & Adaptive Remediation (T01-T11)."""
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from app.extensions import db
from app.models import (
    Assessment,
    AssessmentQuestion,
    Attempt,
    AttemptAnswer,
    Lesson,
    MistakeProgress,
    Question,
    QuestionLesson,
    QuestionOption,
    RemediationSession,
    Subject,
    User,
)
from app.notebook.commands import backfill_mistake_progress
from app.notebook.constants import REMEDIATION_MARKER, VN_TZ, vn_day_start_utc
from app.notebook.remediation import compute_base_quotas, rebalance_quotas
from app.notebook.review_service import (
    ProgressState,
    apply_attempt_progress,
    apply_event_to_state,
    replay_events_to_state,
)


# ---------- Pure unit tests (no DB required) ----------

@pytest.mark.parametrize(
    "total,expected",
    [
        (5, {"mistake": 3, "weak_topic": 1, "challenge": 1}),
        (10, {"mistake": 5, "weak_topic": 3, "challenge": 2}),
        (13, {"mistake": 6, "weak_topic": 4, "challenge": 3}),
        (20, {"mistake": 10, "weak_topic": 6, "challenge": 4}),
        (0, {"mistake": 0, "weak_topic": 0, "challenge": 0}),
    ],
)
def test_quota_largest_remainder_exact(total, expected):
    assert compute_base_quotas(total) == expected


def test_quota_rebalance_when_groups_short():
    base = compute_base_quotas(10)  # 5 / 3 / 2
    avail = {"mistake": 7, "weak_topic": 1, "challenge": 0}
    # shortfall 4 -> mistake has spare 2 (gets 7), weak_topic 0 spare -> total 8
    assert rebalance_quotas(base, avail) == {"mistake": 7, "weak_topic": 1, "challenge": 0}


def test_spaced_repetition_state_machine_t05():
    def vn_dt(day, hour=10, minute=0):
        return datetime(2026, 12, day, hour, minute, tzinfo=VN_TZ).astimezone(timezone.utc)

    # Day 01: wrong -> streak 0, status NEW (not yet reviewed since wrong), next review day 02 00:00 VN
    state = ProgressState()
    state = apply_event_to_state(state, is_correct=False, event_time=vn_dt(1), attempt_id=1)
    assert state.status == "NEW"
    assert state.correct_streak == 0
    assert state.next_review_at == vn_day_start_utc(datetime(2026, 12, 2).date())

    # Same day correct moves to REVIEWING (reviewed) but does NOT undo wrong reset (streak stays 0)
    state = apply_event_to_state(state, is_correct=True, event_time=vn_dt(1, 23, 30), attempt_id=2)
    assert state.status == "REVIEWING"
    assert state.correct_streak == 0
    assert state.mastered_at is None

    # Day 02: two correct answers -> only streak 1 (+3 days -> day 05)
    state = apply_event_to_state(state, is_correct=True, event_time=vn_dt(2, 0, 5), attempt_id=3)
    assert state.correct_streak == 1
    assert state.next_review_at == vn_day_start_utc(datetime(2026, 12, 5).date())
    state = apply_event_to_state(state, is_correct=True, event_time=vn_dt(2, 18, 0), attempt_id=4)
    assert state.correct_streak == 1

    # Day 05: correct -> streak 2 (+7 days -> day 12)
    state = apply_event_to_state(state, is_correct=True, event_time=vn_dt(5), attempt_id=5)
    assert state.correct_streak == 2
    assert state.next_review_at == vn_day_start_utc(datetime(2026, 12, 12).date())
    assert state.mastered_at is None

    # Day 12: correct -> streak 3 -> MASTERED automatic (+14 days -> day 26)
    state = apply_event_to_state(state, is_correct=True, event_time=vn_dt(12), attempt_id=6)
    assert state.correct_streak == 3
    assert state.status == "MASTERED"
    assert state.mastery_source == "automatic"
    assert state.next_review_at == vn_day_start_utc(datetime(2026, 12, 26).date())

    # Day 26: correct -> streak 4 (+30 days)
    state = apply_event_to_state(state, is_correct=True, event_time=vn_dt(26), attempt_id=7)
    assert state.correct_streak == 4
    assert state.next_review_at == vn_day_start_utc(datetime(2026, 12, 26).date() + timedelta(days=30))

    # Wrong answer again clears mastery, returns to NEW, and schedules +1 day
    state = apply_event_to_state(state, is_correct=False, event_time=vn_dt(27), attempt_id=8)
    assert state.status == "NEW"
    assert state.mastered_at is None
    assert state.mastery_source is None
    assert state.correct_streak == 0
    assert state.next_review_at == vn_day_start_utc(datetime(2026, 12, 28).date())


def test_correct_before_mistake_creates_no_error():
    t1 = datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc)
    state, ever_wrong = replay_events_to_state([(t1, 1, True)])
    assert ever_wrong is False
    assert state.correct_streak == 0


# ---------- PostgreSQL integration tests (run when exam_test DB is available) ----------

def _make_subject_with_questions(prefix="IT3080", count=10):
    subj = Subject(code=prefix, name=f"Môn {prefix}", is_active=True)
    db.session.add(subj)
    db.session.flush()
    lessons = []
    for i in range(1, 4):
        l = Lesson(subject_id=subj.id, code=f"{prefix}-L{i}", title=f"Bài {i} - Tầng giao vận" if i == 1 else f"Bài {i}", order_num=i, status="published")
        db.session.add(l)
        lessons.append(l)
    db.session.flush()

    questions = []
    for i in range(count):
        q = Question(
            subject_id=subj.id,
            topic="Tầng giao vận" if i % 2 == 0 else "Mạng IP",
            content=f"Câu hỏi {prefix} #{i + 1}: Tầng giao vận dùng giao thức nào?",
            difficulty=min(10, 2 + (i % 8)),
            explanation=f"Giải thích #{i + 1}",
            is_active=True,
        )
        db.session.add(q)
        db.session.flush()
        opts = [
            QuestionOption(question_id=q.id, content=f"Đáp án A {i}", is_correct=True),
            QuestionOption(question_id=q.id, content=f"Đáp án B {i}", is_correct=False),
            QuestionOption(question_id=q.id, content=f"Đáp án C {i}", is_correct=False),
            QuestionOption(question_id=q.id, content=f"Đáp án D {i}", is_correct=False),
        ]
        db.session.add_all(opts)
        db.session.flush()
        db.session.add(QuestionLesson.link(q, lessons[i % len(lessons)]))
        questions.append(q)

    assess = Assessment(
        subject_id=subj.id,
        title=f"Kiểm tra {prefix}",
        type="quiz",
        duration_minutes=30,
        pass_score=50,
        is_active=True,
    )
    db.session.add(assess)
    db.session.flush()
    for idx, q in enumerate(questions[:5], start=1):
        db.session.add(AssessmentQuestion(assessment_id=assess.id, question_id=q.id, order_num=idx, points=1.0))
    db.session.commit()
    return subj, lessons, questions, assess


def _record_completed_attempt(user, assess, answers, submitted_at):
    """answers: list of (question, selected_option_or_None, is_correct)"""
    att = Attempt(
        user_id=user.id,
        assessment_id=assess.id,
        total_questions=len(answers),
        correct_answers=sum(1 for _, _, ok in answers if ok),
        score=round(sum(1 for _, _, ok in answers if ok) / max(1, len(answers)) * 100, 1),
        start_time=submitted_at - timedelta(minutes=5),
        submit_time=submitted_at,
        status="completed",
    )
    db.session.add(att)
    db.session.flush()
    for q, opt, ok in answers:
        db.session.add(
            AttemptAnswer(
                attempt_id=att.id,
                question_id=q.id,
                selected_option_id=opt.id if opt is not None else None,
                is_correct=ok,
            )
        )
    db.session.commit()
    apply_attempt_progress(att.id, commit=True)
    return att


def test_t01_dedup_multi_lesson_and_last_wrong_preserved(app, demo, login_as):
    subj, lessons, questions, assess = _make_subject_with_questions()
    q = questions[0]
    # Link q to all 3 lessons
    for l in lessons[1:]:
        db.session.add(QuestionLesson.link(q, l))
    db.session.commit()

    wrong_opt = next(o for o in q.options if not o.is_correct)
    right_opt = next(o for o in q.options if o.is_correct)
    student = demo["student"]
    base = datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc)
    for i in range(5):
        _record_completed_attempt(student, assess, [(q, wrong_opt, False)], base + timedelta(hours=i))
    # Later answer correctly
    _record_completed_attempt(student, assess, [(q, right_opt, True)], base + timedelta(days=2))

    client = login_as("student")
    lst = client.get("/api/mistakes").json
    assert lst["pagination"]["total_records"] == 1
    assert lst["data"][0]["wrong_count"] == 5

    detail = client.get(f"/api/mistakes/{q.id}").json["data"]
    assert detail["last_wrong_option_id"] == wrong_opt.id


def test_t02_excludes_unanswered_draft_abandoned_and_other_users(app, demo, login_as):
    subj, lessons, questions, assess = _make_subject_with_questions()
    q = questions[0]
    wrong_opt = next(o for o in q.options if not o.is_correct)
    student = demo["student"]
    teacher = demo["teacher"]

    client = login_as("student")
    empty_sum = client.get("/api/mistakes/summary").json["data"]
    assert empty_sum["total_unique_mistakes"] == 0
    assert empty_sum["progress_percent"] == 0.0

    # Unanswered marked False should be excluded
    att_unans = Attempt(
        user_id=student.id, assessment_id=assess.id, total_questions=1,
        correct_answers=0, score=0.0, status="completed",
        start_time=datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc),
        submit_time=datetime(2026, 12, 1, 9, 5, tzinfo=timezone.utc),
    )
    db.session.add(att_unans)
    db.session.flush()
    db.session.add(AttemptAnswer(attempt_id=att_unans.id, question_id=q.id, selected_option_id=None, is_correct=False))
    # Draft & abandoned
    for st in ("in_progress", "abandoned"):
        att = Attempt(user_id=student.id, assessment_id=assess.id, total_questions=1, status=st)
        db.session.add(att)
        db.session.flush()
        db.session.add(AttemptAnswer(attempt_id=att.id, question_id=q.id, selected_option_id=wrong_opt.id, is_correct=False))
    db.session.commit()

    # Other user wrong answer
    _record_completed_attempt(teacher, assess, [(q, wrong_opt, False)], datetime(2026, 12, 1, 10, 0, tzinfo=timezone.utc))

    assert client.get("/api/mistakes/summary").json["data"]["total_unique_mistakes"] == 0


def test_t03_unaccent_search_and_filters(app, demo, login_as):
    subj, lessons, questions, assess = _make_subject_with_questions()
    student = demo["student"]
    t = datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc)
    for q in questions[:4]:
        wrong_opt = next(o for o in q.options if not o.is_correct)
        _record_completed_attempt(student, assess, [(q, wrong_opt, False)], t)

    client = login_as("student")
    res = client.get("/api/mistakes?search=tang%20giao%20van").json
    assert res["success"] is True
    assert res["pagination"]["total_records"] >= 1


def test_t04_note_optimistic_lock_and_mastery(app, demo, login_as):
    subj, lessons, questions, assess = _make_subject_with_questions()
    q = questions[0]
    wrong_opt = next(o for o in q.options if not o.is_correct)
    _record_completed_attempt(demo["student"], assess, [(q, wrong_opt, False)], datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc))

    client = login_as("student")
    # Missing required fields must return 400 (H03)
    assert client.patch(f"/api/mistakes/{q.id}/note", json={}).status_code == 400
    assert client.patch(f"/api/mistakes/{q.id}/note", json={"note": "x"}).status_code == 400
    assert client.patch(f"/api/mistakes/{q.id}/note", json={"note_version": 0}).status_code == 400
    assert client.patch(f"/api/mistakes/{q.id}/note", json={"note": "x", "note_version": "0"}).status_code == 400
    assert client.patch(f"/api/mistakes/{q.id}/note", json={"note": "x", "note_version": True}).status_code == 400

    # Initial unsaved note_version is 0; saving bumps it to 1
    initial_detail = client.get(f"/api/mistakes/{q.id}").json["data"]
    assert initial_detail["note_version"] == 0

    r1 = client.patch(f"/api/mistakes/{q.id}/note", json={"note": "<b>Ghi chú</b> tiếng Việt", "note_version": 0})
    assert r1.status_code == 200
    ver = r1.json["data"]["note_version"]
    assert ver == 1

    # Conflict with stale version 0 (simulates Tab B saving after Tab A)
    r_conflict = client.patch(f"/api/mistakes/{q.id}/note", json={"note": "Bản cũ", "note_version": 0})
    assert r_conflict.status_code == 409

    # Second valid save increments version to 2
    r2 = client.patch(f"/api/mistakes/{q.id}/note", json={"note": "<b>Ghi chú</b> tiếng Việt", "note_version": ver})
    assert r2.status_code == 200
    ver = r2.json["data"]["note_version"]
    assert ver == 2

    # Over 2000 chars rejected
    r_long = client.patch(f"/api/mistakes/{q.id}/note", json={"note": "x" * 2001, "note_version": ver})
    assert r_long.status_code == 400

    # Mastery toggle preserves note
    m = client.patch(f"/api/mistakes/{q.id}/mastery", json={"mastered": True})
    assert m.status_code == 200
    assert m.json["data"]["status"] == "MASTERED"
    detail = client.get(f"/api/mistakes/{q.id}").json["data"]
    assert detail["note"] == "<b>Ghi chú</b> tiếng Việt"

    # Unmaster puts back to due review
    u = client.patch(f"/api/mistakes/{q.id}/mastery", json={"mastered": False})
    assert u.status_code == 200
    assert u.json["data"]["status"] == "REVIEWING"
    assert u.json["data"]["correct_streak"] == 0


def test_t06_backfill_dry_run_and_idempotent(app, demo):
    subj, lessons, questions, assess = _make_subject_with_questions()
    q = questions[0]
    wrong_opt = next(o for o in q.options if not o.is_correct)
    att = Attempt(
        user_id=demo["student"].id, assessment_id=assess.id, total_questions=1,
        correct_answers=0, score=0.0, status="completed",
        start_time=datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc),
        submit_time=datetime(2026, 12, 1, 9, 5, tzinfo=timezone.utc),
    )
    db.session.add(att)
    db.session.flush()
    db.session.add(AttemptAnswer(attempt_id=att.id, question_id=q.id, selected_option_id=wrong_opt.id, is_correct=False))
    db.session.commit()

    dry = backfill_mistake_progress(dry_run=True)
    assert dry["would_update"] == 1
    assert db.session.scalar(select(MistakeProgress)) is None

    applied = backfill_mistake_progress(dry_run=False)
    assert applied["updated"] == 1
    second = backfill_mistake_progress(dry_run=False)
    assert second["updated"] == 0


def test_t08_t09_remediation_lifecycle_and_kpi_isolation(app, demo, login_as):
    subj, lessons, questions, assess = _make_subject_with_questions(count=12)
    student = demo["student"]
    wrong_opt = next(o for o in questions[0].options if not o.is_correct)
    _record_completed_attempt(student, assess, [(questions[0], wrong_opt, False)], datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc))

    client = login_as("student")
    before_summary = client.get("/api/attempts/summary").json["data"]

    # Preview does not create Attempt
    prev = client.post("/api/remediation/preview", json={
        "mode": "adaptive_remediation",
        "subject_id": subj.id,
        "count": 5,
    })
    assert prev.status_code == 200
    assert prev.json["data"]["can_start"] is True

    # Start with idempotency key
    s1 = client.post("/api/remediation/start", headers={"Idempotency-Key": "k-1"}, json={
        "mode": "mistakes_only",
        "subject_id": subj.id,
        "count": 5,
        "criterion": "selected",
        "selected_question_ids": [questions[0].id],
    })
    assert s1.status_code == 201
    sid = s1.json["data"]["session_id"]

    # Same key + same payload returns same session
    s2 = client.post("/api/remediation/start", headers={"Idempotency-Key": "k-1"}, json={
        "mode": "mistakes_only",
        "subject_id": subj.id,
        "count": 5,
        "criterion": "selected",
        "selected_question_ids": [questions[0].id],
    })
    assert s2.status_code == 200
    assert s2.json["data"]["session_id"] == sid

    # Same key + different payload returns 409
    s3 = client.post("/api/remediation/start", headers={"Idempotency-Key": "k-1"}, json={
        "mode": "mistakes_only",
        "subject_id": subj.id,
        "count": 10,
        "criterion": "selected",
        "selected_question_ids": [questions[0].id],
    })
    assert s3.status_code == 409

    # Never leak is_correct or explanation on resume
    cur_q = client.get(f"/api/remediation/{sid}").json["data"]["current_question"]
    assert "explanation" not in cur_q
    assert all("is_correct" not in o for o in cur_q["options"])

    # Answer question 1
    right_opt = next(o for o in questions[0].options if o.is_correct)
    ans = client.post(f"/api/remediation/{sid}/answer", json={
        "question_id": cur_q["question_id"],
        "selected_option_id": right_opt.id,
    })
    assert ans.status_code == 200
    assert ans.json["data"]["session_completed"] is True

    # Changing finalized answer returns 409
    chg = client.post(f"/api/remediation/{sid}/answer", json={
        "question_id": cur_q["question_id"],
        "selected_option_id": wrong_opt.id,
    })
    assert chg.status_code == 409

    # Official KPI summary is unchanged by remediation session
    after_summary = client.get("/api/attempts/summary").json["data"]
    assert after_summary == before_summary


@pytest.mark.parametrize("bad_bool", ["true", "false", 0, 1, None, [], {}])
def test_m09_strict_boolean_validation(app, demo, login_as, bad_bool):
    subj, lessons, questions, assess = _make_subject_with_questions(count=6)
    wrong_opt = next(o for o in questions[0].options if not o.is_correct)
    _record_completed_attempt(demo["student"], assess, [(questions[0], wrong_opt, False)], datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc))
    client = login_as("student")

    assert client.post("/api/remediation/preview", json={
        "mode": "adaptive_remediation",
        "subject_id": subj.id,
        "count": 5,
        "include_mastered": bad_bool,
    }).status_code == 400

    assert client.patch(f"/api/mistakes/{questions[0].id}/mastery", json={
        "mastered": bad_bool,
    }).status_code == 400


def test_m07_selected_requires_non_empty_ids(app, demo, login_as):
    subj, lessons, questions, assess = _make_subject_with_questions(count=6)
    client = login_as("student")
    for endpoint in ("/api/remediation/preview", "/api/remediation/start"):
        res = client.post(
            endpoint,
            headers={"Idempotency-Key": f"empty-sel-{endpoint}"},
            json={
                "mode": "mistakes_only",
                "subject_id": subj.id,
                "count": 5,
                "criterion": "selected",
                "selected_question_ids": [],
            },
        )
        assert res.status_code == 400


def test_h04_backfill_does_not_regress_newer_progress(app, demo):
    subj, lessons, questions, assess = _make_subject_with_questions(count=4)
    q = questions[0]
    wrong_opt = next(o for o in q.options if not o.is_correct)
    right_opt = next(o for o in q.options if o.is_correct)
    student = demo["student"]
    t1 = datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc)
    t2 = datetime(2026, 12, 5, 9, 0, tzinfo=timezone.utc)
    _record_completed_attempt(student, assess, [(q, wrong_opt, False)], t1)
    newer = _record_completed_attempt(student, assess, [(q, right_opt, True)], t2)

    mp = db.session.get(MistakeProgress, (student.id, q.id))
    assert mp is not None
    assert mp.last_processed_attempt_id == newer.id
    assert mp.correct_streak == 1

    res = backfill_mistake_progress(dry_run=False)
    db.session.refresh(mp)
    assert mp.last_processed_attempt_id == newer.id
    assert mp.correct_streak == 1
    assert res["updated"] == 0


def test_remediation_unique_index_matches_database(app, demo):
    from sqlalchemy import inspect
    from sqlalchemy.exc import IntegrityError

    name = "uq_assessments_remediation_subject"
    index = next(idx for idx in Assessment.__table__.indexes if idx.name == name)
    reflected = next(idx for idx in inspect(db.engine).get_indexes("assessments") if idx["name"] == name)
    assert index.unique and reflected["unique"]
    assert list(index.columns.keys()) == reflected["column_names"] == ["subject_id"]
    assert REMEDIATION_MARKER in str(index.dialect_options["postgresql"]["where"])
    assert REMEDIATION_MARKER in str(reflected["dialect_options"]["postgresql_where"])

    subject, _, _, _ = _make_subject_with_questions(count=1)
    def assessment(description):
        return Assessment(subject_id=subject.id, title="QA", duration_minutes=10,
                          type="practice", description=description)

    db.session.add_all([assessment(None), assessment(None), assessment(REMEDIATION_MARKER)])
    db.session.flush()
    with pytest.raises(IntegrityError) as exc:
        with db.session.begin_nested():
            db.session.add(assessment(REMEDIATION_MARKER))
            db.session.flush()
    assert exc.value.orig.diag.constraint_name == name


def test_legacy_unsaved_note_migration_preserves_history_and_progress(app, demo):
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    from alembic.script import ScriptDirectory

    _, _, questions, _ = _make_subject_with_questions(count=6)
    now = datetime(2026, 12, 12, tzinfo=timezone.utc)
    rows = [
        MistakeProgress(
            user_id=demo["student"].id, question_id=q.id,
            note=note, note_version=version, note_updated_at=edited,
            correct_streak=2, last_wrong_at=now - timedelta(days=5),
            last_reviewed_at=now, next_review_at=now + timedelta(days=7),
            mastered_at=now, mastery_source="manual", version=7,
        )
        for q, (note, version, edited) in zip(questions, [
            (None, 1, None), ("saved", 1, now), (None, 1, now),
            (None, 4, None), ("legacy", 1, None), (None, 0, None),
        ])
    ]
    db.session.add_all(rows)
    db.session.flush()
    table = MistakeProgress.__table__
    stmt = select(table).where(table.c.user_id == demo["student"].id).order_by(table.c.question_id)
    before = [dict(r) for r in db.session.execute(stmt).mappings()]
    assert len(before) == 6
    expected = [dict(r) for r in before]
    expected[0]["note_version"] = 0
    # Run the actual data revision inside this test's transaction without moving the DB head.
    revision = ScriptDirectory("migrations").get_revision("20261221_02")
    assert revision.down_revision == "20261221_01"
    with Operations.context(MigrationContext.configure(db.session.connection())):
        for _ in range(2):
            revision.module.upgrade()
            assert db.session.execute(stmt).mappings().all() == expected


@pytest.mark.parametrize("equal_timestamp", [False, True])
def test_backfill_preview_matches_apply_for_pending_attempt(app, demo, equal_timestamp):
    _, _, questions, assessment = _make_subject_with_questions(count=1)
    student = demo["student"]
    q = questions[0]
    when = datetime(2026, 12, 1, 9, tzinfo=timezone.utc)
    wrong = next(o for o in q.options if not o.is_correct)
    right = next(o for o in q.options if o.is_correct)
    old = _record_completed_attempt(student, assessment, [(q, wrong, False)], when)
    key = (student.id, q.id)
    progress = db.session.get(MistakeProgress, key)
    progress.note = "keep"
    progress.note_version = 3
    progress.note_updated_at = when
    submitted = when if equal_timestamp else when + timedelta(days=1)
    pending = Attempt(
        user_id=student.id, assessment_id=assessment.id, total_questions=1,
        correct_answers=1, score=100, status="completed",
        start_time=submitted - timedelta(minutes=1), submit_time=submitted,
    )
    db.session.add(pending)
    db.session.flush()
    db.session.add(AttemptAnswer(attempt_id=pending.id, question_id=q.id,
                                 selected_option_id=right.id, is_correct=True))
    db.session.commit()
    assert pending.id > old.id
    preview = backfill_mistake_progress(dry_run=True)
    db.session.refresh(progress)
    assert progress.last_processed_attempt_id == old.id
    applied = backfill_mistake_progress(dry_run=False)
    db.session.refresh(progress)
    assert preview["would_update"] == applied["updated"] == 1
    assert progress.last_processed_attempt_id == pending.id
    assert progress.correct_streak == (0 if equal_timestamp else 1)
    assert (progress.note, progress.note_version, progress.note_updated_at) == ("keep", 3, when)
    assert backfill_mistake_progress(dry_run=True)["would_update"] == 0
    assert backfill_mistake_progress(dry_run=False)["updated"] == 0
