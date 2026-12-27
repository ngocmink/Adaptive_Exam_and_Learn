"""Kiểm thử cho hai lỗi đã sửa: chấm điểm phiên luyện tập quá hạn và lộ đáp án của lượt đã hủy."""
from datetime import timedelta
import pytest
from sqlalchemy import select
from app.models import (Assessment, AssessmentQuestion, Attempt, Question, Subject)
from app.models.schema import utcnow


@pytest.fixture
def quiz(database, demo):
    return database.session.scalar(select(Assessment).where(Assessment.title == "Demo fixed quiz"))


def right(q):
    return next(o.id for o in q.options if o.is_correct)


def last_attempt(database, user):
    return database.session.scalar(select(Attempt).where(Attempt.user_id == user.id).order_by(Attempt.id.desc()))


def test_02_practice_over_60_minutes_keeps_score(login_as, database, demo):
    c = login_as("student")
    s = database.session.scalar(select(Subject).where(Subject.is_active.is_(True)))
    d = c.post("/api/practice/start", json={"subject_id": s.id, "target_count": 5}).get_json()["data"]
    aid, qd = d["attempt_id"], d["question"]
    q = database.session.get(Question, qd["id"])
    r = c.post(f"/api/practice/{aid}/answer", json={"question_id": q.id, "selected_option_id": right(q)}).get_json()["data"]
    assert r["is_correct"] and not r["session_completed"]
    a = database.session.get(Attempt, aid)
    a.start_time = utcnow() - timedelta(minutes=61)
    database.session.commit()
    summary = c.get("/api/attempts/summary").get_json()["data"]
    database.session.refresh(a)
    assert a.correct_answers == 1 and a.score == 100.0, f"status={a.status} score={a.score} {a.correct_answers}/{a.total_questions}; summary={summary}"


def test_03_abandoned_attempt_does_not_show_answers(login_as, database, demo, quiz):
    c = login_as("student")
    q = quiz.assessment_questions[0].question
    q.explanation = "GIAITHICH-BIMAT"
    database.session.commit()
    c.get(f"/quiz?id={quiz.id}")
    a1 = last_attempt(database, demo["student"])
    c.get(f"/quiz?id={quiz.id}&retake=1", follow_redirects=True)
    page = c.get(f"/quiz/results?attempt_id={a1.id}")
    assert "GIAITHICH-BIMAT" not in page.get_data(as_text=True), "Lượt abandoned vẫn hiện đáp án"


def test_03b_teacher_can_still_open_abandoned_attempt(login_as, database, demo, quiz):
    c = login_as("student")
    c.get(f"/quiz?id={quiz.id}")
    a1 = last_attempt(database, demo["student"])
    c.get(f"/quiz?id={quiz.id}&retake=1", follow_redirects=True)
    page = login_as("teacher").get(f"/quiz/results?attempt_id={a1.id}")
    assert page.status_code == 200
