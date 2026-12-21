"""Safe JSON serializers for Mistake Notebook & Remediation APIs."""


def _iso(dt):
    return dt.isoformat() if dt is not None else None


def serialize_mistake_list_item(item: dict) -> dict:
    """Serialize one summary card for GET /api/mistakes (no full explanation/options)."""
    return {
        "question_id": item["question_id"],
        "subject_id": item["subject_id"],
        "subject_name": item["subject_name"],
        "topic": item["topic"],
        "lessons": item["lessons"],
        "content": item["content"],
        "difficulty": float(item["difficulty"]),
        "is_active": bool(item["is_active"]),
        "can_practice": bool(item["can_practice"]),
        "wrong_count": int(item["wrong_count"]),
        "last_wrong_at": _iso(item["last_wrong_at"]),
        "last_attempt_id": item["last_attempt_id"],
        "status": item["status"],
        "correct_streak": int(item["correct_streak"]),
        "next_review_at": _iso(item["next_review_at"]),
        "mastered_at": _iso(item["mastered_at"]),
        "mastery_source": item["mastery_source"],
        "is_due": bool(item["is_due"]),
        "has_note": bool(item.get("note")),
        "note_preview": (item["note"][:120] + "…") if item.get("note") and len(item["note"]) > 120 else (item.get("note") or ""),
        "note_version": int(item.get("note_version") if item.get("note_version") is not None else 0),
    }


def serialize_mistake_detail(detail: dict) -> dict:
    return {
        "question_id": detail["question_id"],
        "subject_id": detail["subject_id"],
        "subject_name": detail["subject_name"],
        "topic": detail["topic"],
        "lessons": detail["lessons"],
        "content": detail["content"],
        "difficulty": float(detail["difficulty"]),
        "is_active": bool(detail["is_active"]),
        "can_practice": bool(detail["can_practice"]),
        "explanation": detail["explanation"],
        "wrong_count": int(detail["wrong_count"]),
        "last_wrong_at": _iso(detail["last_wrong_at"]),
        "last_wrong_option_id": detail["last_wrong_option_id"],
        "last_wrong_option_missing": bool(detail.get("last_wrong_option_missing")),
        "options": [
            {
                "id": o["id"],
                "content": o["content"],
                "is_correct": bool(o["is_correct"]),
                "is_last_wrong_selected": o["id"] == detail["last_wrong_option_id"],
            }
            for o in detail["options"]
        ],
        "status": detail["status"],
        "correct_streak": int(detail["correct_streak"]),
        "last_reviewed_at": _iso(detail["last_reviewed_at"]),
        "next_review_at": _iso(detail["next_review_at"]),
        "mastered_at": _iso(detail["mastered_at"]),
        "mastery_source": detail["mastery_source"],
        "is_due": bool(detail["is_due"]),
        "note": detail["note"] or "",
        "note_version": int(detail.get("note_version") if detail.get("note_version") is not None else 0),
        "note_updated_at": _iso(detail["note_updated_at"]),
        "snapshot_notice": detail.get("snapshot_notice"),
        "history": [
            {
                "attempt_id": h["attempt_id"],
                "assessment_title": h["assessment_title"],
                "assessment_type": h["assessment_type"],
                "is_remediation": bool(h["is_remediation"]),
                "is_adaptive": bool(h["is_adaptive"]),
                "is_correct": bool(h["is_correct"]),
                "selected_option_id": h["selected_option_id"],
                "submitted_at": _iso(h["submitted_at"]),
            }
            for h in detail["history"]
        ],
        "history_pagination": detail["history_pagination"],
    }


def serialize_remediation_question(question_payload: dict) -> dict:
    """Serialize an UNANSWERED remediation question — NEVER includes is_correct or explanation."""
    return {
        "question_id": question_payload["question_id"],
        "order_num": question_payload["order_num"],
        "source": question_payload["source"],
        "topic": question_payload.get("topic"),
        "difficulty": float(question_payload["difficulty"]),
        "content": question_payload["content"],
        "options": [
            {"id": o["id"], "content": o["content"]}
            for o in question_payload["options"]
        ],
    }
