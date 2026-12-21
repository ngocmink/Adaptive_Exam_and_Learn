import re

import pytest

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
    QuestionOption,
    Subject,
    User,
)


def _create_user(email: str, role: str, password: str = "Pass@1234", full_name: str | None = None) -> User:
    user = User(
        full_name=full_name or email.split("@")[0].title(),
        email=email,
        role=role,
    )
    user.set_password(password)
    db.session.add(user)
    db.session.flush()
    return user


def _login(client, email: str, password: str = "Pass@1234"):
    return client.post(
        "/api/auth/login",
        json={"email": email, "password": password},
    )


def _start_and_submit_fixed_quiz(client, assessment_id: int, answers_dict: dict[int, int]) -> tuple[int, dict]:
    quiz_page = client.get(f"/quiz?id={assessment_id}&retake=1")
    assert quiz_page.status_code == 200
    match = re.search(r"attemptId:\s*(\d+)", quiz_page.get_data(as_text=True))
    assert match is not None
    attempt_id = int(match.group(1))
    submit_res = client.post(
        f"/api/attempts/{attempt_id}/submit",
        json={"answers": {str(qid): oid for qid, oid in answers_dict.items()}},
    )
    assert submit_res.status_code == 200
    return attempt_id, submit_res.get_json()["data"]


def _create_question_with_options(
    subject_id: int,
    difficulty: float,
    topic: str,
    content: str,
    *,
    is_active: bool = True,
    lesson_id: int | None = None,
    explanation: str | None = "Giai thich chuan.",
) -> tuple[Question, QuestionOption, QuestionOption]:
    q = Question(
        subject_id=subject_id,
        difficulty=difficulty,
        topic=topic,
        content=content,
        explanation=explanation,
        is_active=is_active,
    )
    db.session.add(q)
    db.session.flush()

    if lesson_id is not None:
        lesson = db.session.get(Lesson, lesson_id)
        if lesson is not None:
            db.session.add(QuestionLesson.link(q, lesson))

    opt_correct = QuestionOption(question_id=q.id, content=f"Dap an dung ({difficulty})", is_correct=True)
    opt_wrong_1 = QuestionOption(question_id=q.id, content=f"Dap an sai 1 ({difficulty})", is_correct=False)
    opt_wrong_2 = QuestionOption(question_id=q.id, content=f"Dap an sai 2 ({difficulty})", is_correct=False)
    opt_wrong_3 = QuestionOption(question_id=q.id, content=f"Dap an sai 3 ({difficulty})", is_correct=False)
    db.session.add_all([opt_correct, opt_wrong_1, opt_wrong_2, opt_wrong_3])
    db.session.flush()
    return q, opt_correct, opt_wrong_1


def test_adaptive_practice_level_adjustment_no_repeat_and_exhaustion(client):
    """WBS 3.1 & 3.2: Adaptive practice selects by topic/level, adjusts level, avoids repeats, handles exhaustion, keeps /quiz intact."""
    with client.application.app_context():
        assert len(db.metadata.tables) == 17
        assert {"mistake_progress", "remediation_sessions", "favorite_materials", "question_reports"} <= set(db.metadata.tables.keys())
        student1 = _create_user("adaptive_s1@example.com", "student", full_name="Adaptive One")
        student2 = _create_user("adaptive_s2@example.com", "student", full_name="Adaptive Two")

        subj = Subject(code="MTH301", name="Giai tich Thich ung", is_active=True)
        db.session.add(subj)
        db.session.flush()

        lesson_lim = Lesson(
            subject_id=subj.id,
            code="L01",
            title="Gioi han ham so",
            content="Tom tat gioi han",
            status="published",
        )
        db.session.add(lesson_lim)
        db.session.flush()

        q_easy, opt_e_ok, opt_e_bad = _create_question_with_options(
            subj.id, 3.0, "Gioi han", "Cau de nhat 3.0", lesson_id=lesson_lim.id
        )
        q_mid, opt_m_ok, opt_m_bad = _create_question_with_options(
            subj.id, 5.0, "Gioi han", "Cau trung binh 5.0", lesson_id=lesson_lim.id
        )
        q_hard, opt_h_ok, opt_h_bad = _create_question_with_options(
            subj.id, 7.0, "Gioi han", "Cau kho hon 7.0", lesson_id=lesson_lim.id
        )
        # Out-of-topic question should NOT be selected when topic='Gioi han' is requested
        q_other_topic, _, _ = _create_question_with_options(subj.id, 5.0, "Tich phan", "Cau khac chu de")

        # Fixed assessment remains completely unaffected
        fixed_assess = Assessment(
            subject_id=subj.id,
            title="De thi co dinh M301",
            type="quiz",
            duration_minutes=20,
            pass_score=50,
            is_active=True,
        )
        db.session.add(fixed_assess)
        db.session.flush()
        db.session.add(AssessmentQuestion(assessment_id=fixed_assess.id, question_id=q_mid.id, order_num=1, points=1.0))
        db.session.commit()

        s1_email = student1.email
        s2_email = student2.email
        subj_id = subj.id
        lesson_id = lesson_lim.id
        fixed_id = fixed_assess.id
        q_easy_id, q_mid_id, q_hard_id, q_other_id = q_easy.id, q_mid.id, q_hard.id, q_other_topic.id
        correct_by_qid = {q_easy.id: opt_e_ok.id, q_mid.id: opt_m_ok.id, q_hard.id: opt_h_ok.id}
        wrong_by_qid = {q_easy.id: opt_e_bad.id, q_mid.id: opt_m_bad.id, q_hard.id: opt_h_bad.id}

    assert _login(client, s1_email).status_code == 200

    # Practice page & initial profile
    assert client.get("/practice").status_code == 200
    prof_res = client.get(f"/api/practice/profile?subject_id={subj_id}")
    assert prof_res.status_code == 200
    assert prof_res.get_json()["data"]["level"] == 5.0

    # Start adaptive session scoped to topic='Gioi han', target 5 questions (only 3 exist -> exhaustion test)
    start_res = client.post(
        "/api/practice/start",
        json={"subject_id": subj_id, "lesson_id": lesson_id, "topic": "Gioi han", "target_count": 5},
    )
    assert start_res.status_code == 201
    start_data = start_res.get_json()["data"]
    attempt_id = start_data["attempt_id"]
    first_q = start_data["question"]
    assert first_q["id"] == q_mid_id  # closest to initial 5.0
    assert first_q["id"] != q_other_id

    seen_ids = [first_q["id"]]

    # Answer Q1 RIGHT -> level rises above 5.0, next closest unused is 7.0 (vs 3.0)
    ans1 = client.post(
        f"/api/practice/{attempt_id}/answer",
        json={"question_id": first_q["id"], "selected_option_id": correct_by_qid[first_q["id"]]},
    )
    assert ans1.status_code == 200
    d1 = ans1.get_json()["data"]
    assert d1["is_correct"] is True
    assert d1["new_level"] > d1["previous_level"]
    assert d1["session_completed"] is False
    q2 = d1["next_question"]
    assert q2 is not None and q2["id"] == q_hard_id
    assert q2["id"] not in seen_ids
    seen_ids.append(q2["id"])

    # Answer Q2 WRONG -> level decreases, remaining unused question in topic is 3.0
    ans2 = client.post(
        f"/api/practice/{attempt_id}/answer",
        json={"question_id": q2["id"], "selected_option_id": wrong_by_qid[q2["id"]]},
    )
    assert ans2.status_code == 200
    d2 = ans2.get_json()["data"]
    assert d2["is_correct"] is False
    assert d2["new_level"] < d2["previous_level"]
    assert d2["session_completed"] is False
    q3 = d2["next_question"]
    assert q3 is not None and q3["id"] == q_easy_id
    assert q3["id"] not in seen_ids
    seen_ids.append(q3["id"])

    # Answer Q3 RIGHT -> pool exhausted cleanly & attempt auto-completes (3 questions answered, target was 5)
    ans3 = client.post(
        f"/api/practice/{attempt_id}/answer",
        json={"question_id": q3["id"], "selected_option_id": correct_by_qid[q3["id"]]},
    )
    assert ans3.status_code == 200
    d3 = ans3.get_json()["data"]
    assert d3["session_completed"] is True
    assert d3["completion_reason"] == "pool_exhausted"
    assert d3["answered_count"] == 3
    assert d3["correct_answers"] == 2
    assert len(set(seen_ids)) == 3

    # Start a second session, answer 1 question, and finish early
    start2 = client.post(
        "/api/practice/start",
        json={"subject_id": subj_id, "lesson_id": lesson_id, "topic": "Gioi han", "target_count": 3},
    )
    assert start2.status_code == 201
    attempt2_id = start2.get_json()["data"]["attempt_id"]
    q2_first = start2.get_json()["data"]["question"]
    client.post(
        f"/api/practice/{attempt2_id}/answer",
        json={"question_id": q2_first["id"], "selected_option_id": correct_by_qid[q2_first["id"]]},
    )
    fin2 = client.post(f"/api/practice/{attempt2_id}/finish")
    assert fin2.status_code == 200
    assert fin2.get_json()["data"]["session_completed"] is True
    assert fin2.get_json()["data"]["total_questions"] == 1

    # Adaptive container assessment must remain hidden from public & admin assessment lists
    pub_list = client.get("/api/assessments").get_json()["data"]
    assert all("__ADAPTIVE_ENGINE__" not in (a.get("description") or "") for a in pub_list)
    assert any(a["id"] == fixed_id for a in pub_list)

    # Fixed quiz mode still starts & submits normally
    _, fixed_data = _start_and_submit_fixed_quiz(client, fixed_id, {q_mid_id: correct_by_qid[q_mid_id]})
    assert fixed_data["score"] == 100.0

    # Student 2 cannot touch Student 1's practice session
    assert _login(client, s2_email).status_code == 200
    assert client.post(f"/api/practice/{attempt_id}/finish").status_code == 404


def test_assessment_classification_materials_related_topics_and_visibility(client):
    """WBS 3.3: Admin attaches topic, lessons, and supplementary materials; learners only see active authorized items."""
    with client.application.app_context():
        teacher = _create_user("wbs33_teacher@example.com", "teacher", full_name="Teacher 33")
        student = _create_user("wbs33_student@example.com", "student", full_name="Student 33")

        subj = Subject(code="PHY303", name="Vat ly Co dien", is_active=True)
        db.session.add(subj)
        db.session.flush()

        l1 = Lesson(subject_id=subj.id, code="L1", title="Dong hoc chat diem", content="Tom tat dong hoc", status="published")
        l2 = Lesson(subject_id=subj.id, code="L2", title="Dinh luat Newton", content="Tom tat Newton", status="published")
        l3_hidden = Lesson(
            subject_id=subj.id,
            code="L3",
            title="Co hoc luong tu (an)",
            content="An",
            status="archived",
        )
        db.session.add_all([l1, l2, l3_hidden])
        db.session.flush()

        mat1 = Material(
            subject_id=subj.id,
            title="Tai lieu on tap Dong hoc",
            file_url="/uploads/materials/donghoc.pdf",
            is_active=True,
        )
        mat2 = Material(
            subject_id=subj.id,
            title="Bai tap bo tro Newton",
            file_url="/uploads/materials/newton.pdf",
            is_active=True,
        )
        db.session.add_all([mat1, mat2])
        db.session.flush()
        db.session.add_all([LessonMaterial.link(l1, mat1), LessonMaterial.link(l2, mat2)])

        q, _, _ = _create_question_with_options(subj.id, 5.0, "Dong hoc", "Van toc la gi?")
        db.session.commit()

        teacher_email, student_email = teacher.email, student.email
        subj_id, l1_id, l2_id, l3_id = subj.id, l1.id, l2.id, l3_hidden.id
        mat1_id, mat2_id, q_id = mat1.id, mat2.id, q.id

    # Admin/Teacher creates assessment with classification, lessons, and materials
    assert _login(client, teacher_email).status_code == 200
    create_res = client.post(
        "/api/admin/assessments",
        json={
            "subject_id": subj_id,
            "title": "Kiem tra Co hoc Chuong 1",
            "type": "quiz",
            "duration_minutes": 15,
            "pass_score": 60,
            "topic": "Dong hoc & Luc",
            "lesson_ids": [l1_id, l3_id],
            "material_ids": [mat1_id, mat2_id],
            "question_items": [{"question_id": q_id, "points": 1}],
            "is_active": True,
        },
    )
    assert create_res.status_code == 201
    assess_id = create_res.get_json()["data"]["id"]

    # Admin list keeps contract (no 'questions' key) and includes classification metadata
    list_res = client.get(f"/api/admin/assessments?subject_id={subj_id}").get_json()
    item = next(a for a in list_res["data"] if a["id"] == assess_id)
    assert "questions" not in item
    assert item["topic"] == "Dong hoc & Luc"
    assert item["material_count"] == 2

    # Teacher updates links: swap to lesson l2 and remove mat2
    upd_res = client.put(
        f"/api/admin/assessments/{assess_id}",
        json={
            "topic": "Dong luc hoc Newton",
            "lesson_ids": [l1_id, l2_id],
            "material_ids": [mat1_id],
        },
    )
    assert upd_res.status_code == 200
    upd_detail = client.get(f"/api/admin/assessments/{assess_id}").get_json()["data"]
    assert upd_detail["topic"] == "Dong luc hoc Newton"
    assert set(upd_detail["lesson_ids"]) == {l1_id, l2_id}
    assert upd_detail["material_ids"] == [mat1_id]

    # Anonymous user cannot view learner assessment resources
    client.post("/api/auth/logout")
    assert client.get(f"/api/assessments/{assess_id}/resources").status_code == 401

    # Learner views resources, openable material link, and related topics, while inactive/archived items stay hidden
    assert _login(client, student_email).status_code == 200
    res_resp = client.get(f"/api/assessments/{assess_id}/resources")
    assert res_resp.status_code == 200
    rdata = res_resp.get_json()["data"]
    assert rdata["topic"] == "Dong luc hoc Newton"
    assert [m["id"] for m in rdata["materials"]] == [mat1_id]
    assert rdata["materials"][0]["reading_url"].startswith("/reading")
    assert rdata["materials"][0]["file_endpoint"].startswith("/api/materials/")
    related_ids = {t["id"] for t in rdata["related_topics"] if t["id"] is not None}
    assert {l1_id, l2_id}.issubset(related_ids)
    assert l3_id not in related_ids

    # Filtering assessments by lesson_id works via explicit classification link
    filtered_assessments = client.get(f"/api/assessments?lesson_id={l2_id}").get_json()["data"]
    assert any(a["id"] == assess_id for a in filtered_assessments)

    # Disabling material hides it from learner immediately
    assert _login(client, teacher_email).status_code == 200
    assert client.patch(f"/api/admin/materials/{mat1_id}/toggle-status").status_code == 200
    assert _login(client, student_email).status_code == 200
    res_after_hide = client.get(f"/api/assessments/{assess_id}/resources").get_json()["data"]
    assert res_after_hide["materials"] == []


def test_result_analysis_learning_rules_reasons_edge_cases_and_privacy(client):
    """WBS 3.4: Result analysis applies LearningRule, explains reasons, handles no_review_needed & no_matching_content, enforces ownership."""
    with client.application.app_context():
        teacher = _create_user("wbs34_teacher@example.com", "teacher", full_name="Teacher 34")
        s1 = _create_user("wbs34_s1@example.com", "student", full_name="Student One")
        s2 = _create_user("wbs34_s2@example.com", "student", full_name="Student Two")

        subj_rich = Subject(code="CHM101", name="Hoa hoc Dai cuong", is_active=True)
        subj_empty = Subject(code="PHI101", name="Triet hoc Co ban", is_active=True)
        db.session.add_all([subj_rich, subj_empty])
        db.session.flush()

        mat_chm = Material(
            subject_id=subj_rich.id,
            title="Tai lieu on tap Hoa huu co",
            file_url="/uploads/materials/hoa_huu_co.pdf",
            is_active=True,
        )
        db.session.add(mat_chm)
        db.session.flush()

        q_chm1, ok_c1, bad_c1 = _create_question_with_options(subj_rich.id, 4.0, "Hoa huu co", "Ankan co cong thuc?")
        q_chm2, ok_c2, bad_c2 = _create_question_with_options(subj_rich.id, 6.0, "Hoa vo co", "Axit HCl la gi?")
        q_phi, _, bad_phi = _create_question_with_options(subj_empty.id, 5.0, "Logic hoc", "Menh de la gi?")

        assess_chm = Assessment(
            subject_id=subj_rich.id, title="De kiem tra Hoa", type="quiz", duration_minutes=20, pass_score=50, is_active=True
        )
        assess_chm_practice = Assessment(
            subject_id=subj_rich.id, title="Bai luyen tap Hoa", type="practice", duration_minutes=15, pass_score=50, is_active=True
        )
        assess_phi = Assessment(
            subject_id=subj_empty.id, title="De kiem tra Triet", type="quiz", duration_minutes=15, pass_score=50, is_active=True
        )
        db.session.add_all([assess_chm, assess_chm_practice, assess_phi])
        db.session.flush()
        db.session.add_all(
            [
                AssessmentQuestion(assessment_id=assess_chm.id, question_id=q_chm1.id, order_num=1),
                AssessmentQuestion(assessment_id=assess_chm.id, question_id=q_chm2.id, order_num=2),
                AssessmentQuestion(assessment_id=assess_chm_practice.id, question_id=q_chm1.id, order_num=1),
                AssessmentQuestion(assessment_id=assess_phi.id, question_id=q_phi.id, order_num=1),
            ]
        )
        db.session.commit()

        teacher_email, s1_email, s2_email = teacher.email, s1.email, s2.email
        subj_rich_id = subj_rich.id
        mat_chm_id = mat_chm.id
        assess_chm_id, assess_chm_practice_id, assess_phi_id = assess_chm.id, assess_chm_practice.id, assess_phi.id
        q_c1_id, q_c2_id, q_p_id = q_chm1.id, q_chm2.id, q_phi.id
        ok_map = {q_chm1.id: ok_c1.id, q_chm2.id: ok_c2.id}
        bad_map = {q_chm1.id: bad_c1.id, q_chm2.id: bad_c2.id, q_phi.id: bad_phi.id}

    # Admin/Teacher creates, lists, updates, and tests LearningRule CRUD for CHM101
    assert _login(client, teacher_email).status_code == 200
    rule_res = client.post(
        "/api/admin/learning-rules",
        json={
            "subject_id": subj_rich_id,
            "trigger_condition": "topic:Hoa huu co < 60",
            "recommended_action": "Can on lai kien thuc nen tang Hoa huu co ngay.",
            "target_material_id": mat_chm_id,
        },
    )
    assert rule_res.status_code == 201
    rule_id = rule_res.get_json()["data"]["id"]

    rules_list = client.get(f"/api/admin/learning-rules?subject_id={subj_rich_id}").get_json()["data"]
    assert any(r["id"] == rule_id and r["target_material_id"] == mat_chm_id for r in rules_list)

    upd_rule = client.put(
        f"/api/admin/learning-rules/{rule_id}",
        json={"recommended_action": "On lai Hoa huu co theo LearningRule cap nhat."},
    )
    assert upd_rule.status_code == 200

    assert _login(client, s1_email).status_code == 200

    # Case 1: Weak attempt on CHM101 (0/2 wrong) -> triggers LearningRule + recommends material & practice + reason
    a1, _ = _start_and_submit_fixed_quiz(
        client,
        assess_chm_id,
        {q_c1_id: bad_map[q_c1_id], q_c2_id: bad_map[q_c2_id]},
    )
    rec1 = client.get(f"/api/attempts/{a1}/recommendations").get_json()["data"]
    assert rec1["status_code"] == "recommendations_ready"
    assert len(rec1["triggered_rules"]) >= 1
    assert any(m["id"] == mat_chm_id and "LearningRule" in m["reason"] for m in rec1["recommended_materials"])
    assert any(p["id"] == assess_chm_practice_id for p in rec1["recommended_assessments"])
    assert len(rec1["adaptive_suggestions"]) >= 1
    assert len(rec1["weak_topics"]) >= 1

    # Case 2: Perfect attempt (100%) -> no_review_needed message
    a2, _ = _start_and_submit_fixed_quiz(
        client,
        assess_chm_id,
        {q_c1_id: ok_map[q_c1_id], q_c2_id: ok_map[q_c2_id]},
    )
    rec2 = client.get(f"/api/attempts/{a2}/recommendations").get_json()["data"]
    assert rec2["status_code"] == "no_review_needed"
    assert rec2["needs_review"] is False
    assert rec2["message"]

    # Case 3: Weak attempt on PHI101 (0/1, no active materials & no practice assessments) -> no_matching_content
    a3, _ = _start_and_submit_fixed_quiz(
        client,
        assess_phi_id,
        {q_p_id: bad_map[q_p_id]},
    )
    rec3 = client.get(f"/api/attempts/{a3}/recommendations").get_json()["data"]
    assert rec3["status_code"] == "no_matching_content"
    assert rec3["needs_review"] is True
    assert rec3["has_matching_content"] is False
    assert rec3["message"]
    assert len(rec3["adaptive_suggestions"]) == 1

    # Overview /api/recommendations aggregates for logged-in student
    overview_rec = client.get("/api/recommendations")
    assert overview_rec.status_code == 200
    assert overview_rec.get_json()["data"]["has_attempts"] is True

    # Privacy: another student cannot read Student 1's recommendations
    assert _login(client, s2_email).status_code == 200
    assert client.get(f"/api/attempts/{a1}/recommendations").status_code == 404

    # Cleanup rule delete check by teacher
    assert _login(client, teacher_email).status_code == 200
    assert client.delete(f"/api/admin/learning-rules/{rule_id}").status_code == 200


def test_admin_analytics_metrics_distribution_hardest_items_and_rbac(client):
    """WBS 3.5: Admin analytics reports exact KPIs, score distribution, question bank usage, hardest questions/topics, and enforces RBAC."""
    with client.application.app_context():
        admin = _create_user("wbs35_admin@example.com", "admin", full_name="Admin 35")
        student = _create_user("wbs35_student@example.com", "student", full_name="Student 35")

        subj = Subject(code="ENG305", name="Tieng Anh Chuyen nganh", is_active=True)
        db.session.add(subj)
        db.session.flush()

        q_hard, opt_h_ok, opt_h_bad = _create_question_with_options(subj.id, 8.0, "Grammar", "Hard grammar question")
        q_easy, opt_e_ok, _ = _create_question_with_options(subj.id, 3.0, "Vocabulary", "Easy vocab question")
        _create_question_with_options(subj.id, 5.0, "Reading", "Unused question")

        assess = Assessment(
            subject_id=subj.id, title="De danh gia ENG305", type="exam", duration_minutes=30, pass_score=50, is_active=True
        )
        db.session.add(assess)
        db.session.flush()
        db.session.add_all(
            [
                AssessmentQuestion(assessment_id=assess.id, question_id=q_hard.id, order_num=1),
                AssessmentQuestion(assessment_id=assess.id, question_id=q_easy.id, order_num=2),
            ]
        )

        # Seed 3 attempts: 1 passed (100%), 1 failed (50% with q_hard wrong), 1 in_progress
        att_pass = Attempt(
            user_id=student.id,
            assessment_id=assess.id,
            status="completed",
            total_questions=2,
            correct_answers=2,
            score=100.0,
        )
        att_fail = Attempt(
            user_id=student.id,
            assessment_id=assess.id,
            status="completed",
            total_questions=2,
            correct_answers=1,
            score=50.0,
        )
        att_open = Attempt(user_id=student.id, assessment_id=assess.id, status="in_progress", total_questions=2, correct_answers=0)
        db.session.add_all([att_pass, att_fail, att_open])
        db.session.flush()

        db.session.add_all(
            [
                AttemptAnswer(attempt_id=att_pass.id, question_id=q_hard.id, selected_option_id=opt_h_ok.id, is_correct=True),
                AttemptAnswer(attempt_id=att_pass.id, question_id=q_easy.id, selected_option_id=opt_e_ok.id, is_correct=True),
                AttemptAnswer(attempt_id=att_fail.id, question_id=q_hard.id, selected_option_id=opt_h_bad.id, is_correct=False),
                AttemptAnswer(attempt_id=att_fail.id, question_id=q_easy.id, selected_option_id=opt_e_ok.id, is_correct=True),
            ]
        )
        db.session.commit()

        admin_email, student_email = admin.email, student.email
        subj_id, assess_id, q_hard_id = subj.id, assess.id, q_hard.id

    # RBAC: anonymous & student blocked
    assert client.get("/api/admin/analytics").status_code == 401
    assert _login(client, student_email).status_code == 200
    assert client.get("/api/admin/analytics").status_code == 403
    assert client.get("/admin/analytics").status_code == 302

    # Admin accesses /admin/analytics & /api/admin/analytics
    assert _login(client, admin_email).status_code == 200
    assert client.get("/admin/analytics").status_code == 200

    res = client.get(f"/api/admin/analytics?subject_id={subj_id}&assessment_id={assess_id}")
    assert res.status_code == 200
    data = res.get_json()["data"]
    summary = data["summary"]
    assert summary["started_attempts"] == 3
    assert summary["completed_attempts"] == 2
    assert summary["in_progress_attempts"] == 1
    assert summary["completion_rate"] == pytest.approx(66.7, abs=0.1)
    assert summary["average_score"] == 75.0
    assert summary["pass_rate"] == 100.0  # both 100% and 50% >= pass_score 50

    dist_map = {b["label"]: b["count"] for b in data["score_distribution"]}
    assert dist_map["40 - 60"] == 1
    assert dist_map["80 - 100"] == 1

    qb = data["question_bank"]
    assert qb["total_questions"] == 3
    assert qb["used_in_assessments"] == 2
    assert qb["answered_questions"] == 2
    assert qb["unused_questions"] == 1

    hardest_q = data["hardest_questions"][0]
    assert hardest_q["id"] == q_hard_id
    assert hardest_q["answer_count"] == 2
    assert hardest_q["wrong_rate"] == 50.0

    hardest_topic = data["hardest_topics"][0]
    assert hardest_topic["topic"] == "Grammar"
    assert hardest_topic["answer_count"] == 2
    assert hardest_topic["wrong_rate"] == 50.0
