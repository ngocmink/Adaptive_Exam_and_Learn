"""Báo lỗi câu hỏi: learners report questions they answered; staff review, respond and resolve."""
import re

from app.extensions import db
from app.models import (
    Assessment,
    AssessmentQuestion,
    Question,
    QuestionOption,
    QuestionReport,
    Subject,
    User,
)


def _user(email, role="student"):
    u = User(full_name=email.split("@")[0].title(), email=email, role=role)
    u.set_password("Pass@1234")
    db.session.add(u)
    db.session.flush()
    return u


def _login(client, email):
    client.post("/api/auth/logout")
    res = client.post("/api/auth/login", json={"email": email, "password": "Pass@1234"})
    assert res.status_code == 200


def _question(subject_id, content):
    q = Question(subject_id=subject_id, difficulty=5, topic="SQL", content=content, explanation="Giai thich", is_active=True)
    db.session.add(q)
    db.session.flush()
    opts = [QuestionOption(question_id=q.id, content=f"Dap an {i}", is_correct=(i == 0)) for i in range(4)]
    db.session.add_all(opts)
    db.session.flush()
    return q, opts


def _setup(app):
    with app.app_context():
        s1, s2, s3 = _user("qr_s1@example.com"), _user("qr_s2@example.com"), _user("qr_s3@example.com")
        teacher = _user("qr_teacher@example.com", "teacher")
        subj = Subject(code="QR101", name="Bao loi", is_active=True)
        db.session.add(subj)
        db.session.flush()
        q1, o1 = _question(subj.id, "Cau 1 trong de")
        q2, _ = _question(subj.id, "Cau 2 trong de")
        q_unseen, _ = _question(subj.id, "Cau chua lam")
        quiz = Assessment(subject_id=subj.id, title="De QR", type="quiz", duration_minutes=30, pass_score=50, is_active=True)
        db.session.add(quiz)
        db.session.flush()
        db.session.add_all([
            AssessmentQuestion(assessment_id=quiz.id, question_id=q1.id, order_num=1, points=1),
            AssessmentQuestion(assessment_id=quiz.id, question_id=q2.id, order_num=2, points=1),
        ])
        db.session.commit()
        return {
            "s1": s1.email, "s2": s2.email, "s3": s3.email, "teacher": teacher.email,
            "quiz": quiz.id, "q1": q1.id, "q2": q2.id, "q_unseen": q_unseen.id,
            "q1_wrong": o1[1].id, "subject": subj.id,
        }


def _do_quiz(client, d):
    page = client.get(f"/quiz?id={d['quiz']}&retake=1")
    attempt_id = int(re.search(r"attemptId:\s*(\d+)", page.get_data(as_text=True)).group(1))
    res = client.post(f"/api/attempts/{attempt_id}/submit", json={"answers": {str(d["q1"]): d["q1_wrong"]}})
    assert res.status_code == 200
    return attempt_id


def test_learner_can_report_answered_question_once(client, app):
    d = _setup(app)
    _login(client, d["s1"])

    # Cannot report before answering, nor a question never seen
    assert client.post(f"/api/questions/{d['q1']}/reports", json={"category": "wrong_answer"}).status_code == 404
    attempt_id = _do_quiz(client, d)
    assert client.post(f"/api/questions/{d['q_unseen']}/reports", json={"category": "unclear"}).status_code == 404

    # Results page shows report buttons to the owner
    html = client.get(f"/quiz/results?attempt_id={attempt_id}").get_data(as_text=True)
    assert f'data-report-question="{d["q1"]}"' in html
    assert "js/question_report.js" in html

    # Validation
    assert client.post(f"/api/questions/{d['q1']}/reports", json={"category": "bogus"}).status_code == 400
    assert client.post(f"/api/questions/{d['q1']}/reports", json={"category": "other"}).status_code == 400
    assert client.post(f"/api/questions/{d['q1']}/reports", json={"category": "unclear", "description": "x" * 1001}).status_code == 400

    # Unanswered question inside a submitted attempt can still be reported
    ok = client.post(
        f"/api/questions/{d['q1']}/reports",
        json={"category": "wrong_answer", "description": "Dap an dung phai la B", "attempt_id": attempt_id},
    )
    assert ok.status_code == 201
    assert ok.get_json()["data"]["status"] == "pending"
    assert client.post(f"/api/questions/{d['q2']}/reports", json={"category": "display_error"}).status_code == 201

    # Duplicate pending report is rejected
    dup = client.post(f"/api/questions/{d['q1']}/reports", json={"category": "unclear"})
    assert dup.status_code == 409

    mine = client.get("/api/my/question-reports").get_json()
    assert mine["pagination"]["total_records"] == 2
    assert client.get("/api/my/question-reports?status=resolved").get_json()["pagination"]["total_records"] == 0
    assert client.get("/reports").status_code == 200


def test_staff_queue_orders_by_report_count_and_handles_reports(client, app):
    d = _setup(app)
    for email in (d["s1"], d["s2"], d["s3"]):
        _login(client, email)
        _do_quiz(client, d)
        assert client.post(f"/api/questions/{d['q1']}/reports", json={"category": "wrong_answer"}).status_code == 201
    _login(client, d["s1"])
    assert client.post(f"/api/questions/{d['q2']}/reports", json={"category": "unclear"}).status_code == 201

    # Students cannot access staff endpoints
    assert client.get("/api/admin/question-reports").status_code == 403
    assert client.get("/admin/question-reports").status_code == 302

    _login(client, d["teacher"])
    assert client.get("/admin/question-reports").status_code == 200
    queue = client.get("/api/admin/question-reports").get_json()
    assert queue["pagination"]["total_records"] == 4
    first = queue["data"][0]
    assert first["question_id"] == d["q1"] and first["pending_reports_for_question"] == 3
    assert first["reporter"]["full_name"] and len(first["options"]) == 4
    assert queue["data"][-1]["question_id"] == d["q2"]
    assert client.get("/api/admin/question-reports?category=unclear").get_json()["pagination"]["total_records"] == 1
    summary = client.get("/api/admin/question-reports/summary").get_json()["data"]
    assert summary["by_status"]["pending"] == 4

    # Rejecting requires a reason
    q2_report = queue["data"][-1]["id"]
    assert client.patch(f"/api/admin/question-reports/{q2_report}", json={"status": "rejected"}).status_code == 400
    rej = client.patch(f"/api/admin/question-reports/{q2_report}", json={"status": "rejected", "staff_response": "De da du du kien"})
    assert rej.status_code == 200 and rej.get_json()["data"]["handled_by"]

    # Resolve all 3 pending reports of q1 at once
    res = client.patch(
        f"/api/admin/question-reports/{first['id']}",
        json={"status": "resolved", "staff_response": "Da sua dap an", "apply_to_all_pending": True},
    )
    assert res.status_code == 200 and res.get_json()["data"]["affected"] == 3
    assert client.get("/api/admin/question-reports").get_json()["pagination"]["total_records"] == 0

    # Learner sees the staff response; can report the same question again after it was handled
    _login(client, d["s2"])
    mine = client.get("/api/my/question-reports").get_json()["data"]
    assert mine[0]["status"] == "resolved" and mine[0]["staff_response"] == "Da sua dap an"
    assert client.post(f"/api/questions/{d['q1']}/reports", json={"category": "unclear"}).status_code == 201

    # Re-opening a handled report is blocked while the learner already has another pending one
    _login(client, d["teacher"])
    with app.app_context():
        handled = db.session.query(QuestionReport).filter_by(question_id=d["q1"], status="resolved").join(User, User.id == QuestionReport.user_id).filter(User.email == d["s2"]).one().id
    assert client.patch(f"/api/admin/question-reports/{handled}", json={"status": "pending"}).status_code == 409


def test_practice_answers_are_reportable_and_reports_are_private(client, app):
    d = _setup(app)
    _login(client, d["s1"])
    start = client.post("/api/practice/start", json={"subject_id": d["subject"], "target_count": 1}).get_json()["data"]
    qid = start["question"]["id"]
    # Shown but not yet answered -> not reportable
    assert client.post(f"/api/questions/{qid}/reports", json={"category": "unclear"}).status_code == 404
    opt = start["question"]["options"][0]["id"]
    client.post(f"/api/practice/{start['attempt_id']}/answer", json={"question_id": qid, "selected_option_id": opt})
    assert client.post(f"/api/questions/{qid}/reports", json={"category": "unclear"}).status_code == 201

    _login(client, d["s2"])
    assert client.get("/api/my/question-reports").get_json()["pagination"]["total_records"] == 0
    client.post("/api/auth/logout")
    assert client.get("/api/my/question-reports").status_code == 401
    assert client.post(f"/api/questions/{qid}/reports", json={"category": "unclear"}).status_code == 401
