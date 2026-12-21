"""Spaced-repetition progress state machine and atomic attempt integration.

All rules are deterministic and shared between online processing and CLI backfill.
"""
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.extensions import db
from app.models import Attempt, AttemptAnswer, MistakeProgress
from app.notebook.constants import (
    MASTERY_STREAK_THRESHOLD,
    MAX_NOTE_LENGTH,
    ensure_utc,
    interval_days_for_streak,
    is_due,
    now_utc,
    to_vn_date,
    vn_day_start_utc,
)


@dataclass
class ProgressState:
    correct_streak: int = 0
    last_reviewed_at: Optional[datetime] = None
    last_counted_correct_at: Optional[datetime] = None
    last_wrong_at: Optional[datetime] = None
    last_processed_attempt_id: Optional[int] = None
    next_review_at: Optional[datetime] = None
    mastered_at: Optional[datetime] = None
    mastery_source: Optional[str] = None
    unmastered_at: Optional[datetime] = None

    @property
    def status(self) -> str:
        """Return canonical status:
        - MASTERED: mastered automatically (streak>=3) or manually
        - NEW: missed and not yet reviewed since the last wrong answer
        - REVIEWING: actively being reviewed (or manually unmastered) and not yet mastered
        """
        if self.mastered_at is not None:
            return "MASTERED"
        if self.last_reviewed_at is None:
            return "NEW"
        if self.last_wrong_at is not None and ensure_utc(self.last_reviewed_at) <= ensure_utc(self.last_wrong_at):
            return "NEW"
        return "REVIEWING"


def compute_next_review_utc(event_time: datetime, days: int) -> datetime:
    """Schedule review at 00:00 Asia/Ho_Chi_Minh, `days` after event_time's VN date."""
    vn_d = to_vn_date(event_time) + timedelta(days=days)
    return vn_day_start_utc(vn_d)


def _watermark_time(state: ProgressState) -> Optional[datetime]:
    candidates = [t for t in (ensure_utc(state.last_reviewed_at), ensure_utc(state.last_wrong_at)) if t is not None]
    return max(candidates) if candidates else None


def apply_event_to_state(
    state: ProgressState,
    *,
    is_correct: bool,
    event_time: datetime,
    attempt_id: Optional[int] = None,
    has_prior_mistake: bool = True,
) -> ProgressState:
    """Apply a single completed answered event to ProgressState (pure function).

    Rules:
    - Correct before any mistake does not create a mistake entry.
    - Wrong at any valid completed session:
      * Clears mastery (even manual)
      * Resets correct_streak to 0
      * Clears last_reviewed_at so status becomes NEW
      * Schedules next_review_at = +1 day (VN date boundary)
      * Preserves note (handled outside ProgressState)
    - Correct on the same VN day as last_wrong_at:
      * Marks last_reviewed_at (moves to REVIEWING) so user sees review attempt,
        but does NOT undo the wrong reset (streak stays 0, mastery stays cleared).
    - Repeated correct answers on the same VN day do NOT increment streak or push next_review_at.
    - Correct answers on distinct VN days advance streak: 1->+3d, 2->+7d, 3->+14d, >=4->+30d.
    - Reaching streak >= 3 automatically marks MASTERED (mastery_source='automatic'),
      unless manual unmaster occurred at/after this event.
    """
    ev_utc = ensure_utc(event_time)
    ev_date = to_vn_date(ev_utc)

    # Ignore events older than an already processed attempt/time (tie-broken by attempt_id)
    if state.last_processed_attempt_id is not None and attempt_id is not None:
        ref_time = _watermark_time(state)
        if ref_time is not None:
            if ev_utc < ref_time or (
                ev_utc == ref_time and attempt_id <= state.last_processed_attempt_id
            ):
                return state

    if not is_correct:
        state.correct_streak = 0
        state.last_wrong_at = ev_utc
        state.last_reviewed_at = None
        state.next_review_at = compute_next_review_utc(ev_utc, 1)
        state.mastered_at = None
        state.mastery_source = None
        if attempt_id is not None:
            state.last_processed_attempt_id = attempt_id
        return state

    # Correct answer: only matters if this question has been missed before
    if not has_prior_mistake:
        return state

    # Same VN day after a wrong answer does not undo the reset (streak stays 0)
    if state.last_wrong_at is not None and to_vn_date(state.last_wrong_at) == ev_date:
        state.last_reviewed_at = ev_utc
        if attempt_id is not None:
            state.last_processed_attempt_id = attempt_id
        return state

    # Repeated correct answer on the same VN day does not advance streak or schedule
    if (
        state.last_counted_correct_at is not None
        and to_vn_date(state.last_counted_correct_at) == ev_date
    ):
        state.last_reviewed_at = ev_utc
        if attempt_id is not None:
            state.last_processed_attempt_id = attempt_id
        return state

    # Distinct VN day correct review
    state.correct_streak += 1
    state.last_counted_correct_at = ev_utc
    state.last_reviewed_at = ev_utc
    days = interval_days_for_streak(state.correct_streak)
    state.next_review_at = compute_next_review_utc(ev_utc, days)

    if state.correct_streak >= MASTERY_STREAK_THRESHOLD and state.mastered_at is None:
        # Don't auto-restore mastery if an explicit manual unmaster happened at or after ev_utc
        if state.unmastered_at is None or ev_utc > ensure_utc(state.unmastered_at):
            state.mastered_at = ev_utc
            state.mastery_source = "automatic"

    if attempt_id is not None:
        state.last_processed_attempt_id = attempt_id
    return state


def replay_events_to_state(events, initial_state: Optional[ProgressState] = None) -> tuple[ProgressState, bool]:
    """Replay sorted (event_time, attempt_id, is_correct) events.

    Returns (state, ever_wrong).
    """
    state = initial_state if initial_state is not None else ProgressState()
    ever_wrong = (
        state.last_wrong_at is not None
        or state.mastered_at is not None
        or state.correct_streak > 0
    )
    for ev_time, att_id, is_corr in events:
        if not is_corr:
            ever_wrong = True
        state = apply_event_to_state(
            state,
            is_correct=is_corr,
            event_time=ev_time,
            attempt_id=att_id,
            has_prior_mistake=ever_wrong,
        )
    return state, ever_wrong


def _load_progress_row_for_update(user_id: int, question_id: int) -> Optional[MistakeProgress]:
    return db.session.scalar(
        select(MistakeProgress)
        .where(
            MistakeProgress.user_id == user_id,
            MistakeProgress.question_id == question_id,
        )
        .with_for_update()
    )


def _upsert_progress_shell(user_id: int, question_id: int, now: datetime) -> MistakeProgress:
    """Safely insert a mistake_progress row if missing (concurrency-safe on Postgres)."""
    stmt = (
        pg_insert(MistakeProgress)
        .values(
            user_id=user_id,
            question_id=question_id,
            note_version=0,
            correct_streak=0,
            updated_at=now,
            version=1,
        )
        .on_conflict_do_nothing(index_elements=["user_id", "question_id"])
    )
    db.session.execute(stmt)
    return _load_progress_row_for_update(user_id, question_id)


def _state_from_row(row: MistakeProgress) -> ProgressState:
    return ProgressState(
        correct_streak=row.correct_streak or 0,
        last_reviewed_at=ensure_utc(row.last_reviewed_at),
        last_counted_correct_at=ensure_utc(row.last_counted_correct_at),
        last_wrong_at=ensure_utc(row.last_wrong_at),
        last_processed_attempt_id=row.last_processed_attempt_id,
        next_review_at=ensure_utc(row.next_review_at),
        mastered_at=ensure_utc(row.mastered_at),
        mastery_source=row.mastery_source,
        unmastered_at=ensure_utc(row.unmastered_at),
    )


def _write_state_to_row(row: MistakeProgress, state: ProgressState, now: datetime):
    row.correct_streak = state.correct_streak
    row.last_reviewed_at = state.last_reviewed_at
    row.last_counted_correct_at = state.last_counted_correct_at
    row.last_wrong_at = state.last_wrong_at
    row.last_processed_attempt_id = state.last_processed_attempt_id
    row.next_review_at = state.next_review_at
    row.mastered_at = state.mastered_at
    row.mastery_source = state.mastery_source
    row.unmastered_at = state.unmastered_at
    row.updated_at = now
    row.version = (row.version or 0) + 1


def _fetch_question_history_events(user_id: int, question_id: int):
    """Fetch all completed, answered events for (user_id, question_id) in chronological order."""
    rows = db.session.execute(
        select(Attempt.submit_time, Attempt.start_time, Attempt.id, AttemptAnswer.is_correct)
        .join(Attempt, Attempt.id == AttemptAnswer.attempt_id)
        .where(
            Attempt.user_id == user_id,
            Attempt.status == "completed",
            AttemptAnswer.question_id == question_id,
            AttemptAnswer.selected_option_id.is_not(None),
            AttemptAnswer.is_correct.is_not(None),
        )
        .order_by(
            db.func.coalesce(Attempt.submit_time, Attempt.start_time).asc(),
            Attempt.id.asc(),
        )
    ).all()
    return [
        (ensure_utc(r.submit_time or r.start_time), r.id, bool(r.is_correct))
        for r in rows
    ]


def apply_attempt_progress(attempt_id: int, *, commit: bool = False) -> int:
    """Atomically apply mistake progress for a completed attempt (at most once).

    Locks the Attempt row FOR UPDATE, checks status == 'completed' and
    progress_processed_at IS NULL, then locks/upserts MistakeProgress rows in
    ascending question_id order to prevent deadlocks.
    """
    attempt = db.session.scalar(
        select(Attempt).where(Attempt.id == attempt_id).with_for_update()
    )
    if attempt is None or attempt.status != "completed":
        return 0
    if attempt.progress_processed_at is not None:
        return 0

    now = now_utc()
    event_time = ensure_utc(attempt.submit_time or attempt.start_time or now)

    answers = db.session.scalars(
        select(AttemptAnswer)
        .where(
            AttemptAnswer.attempt_id == attempt.id,
            AttemptAnswer.selected_option_id.is_not(None),
            AttemptAnswer.is_correct.is_not(None),
        )
        .order_by(AttemptAnswer.question_id.asc())
    ).all()

    if not answers:
        attempt.progress_processed_at = now
        db.session.flush()
        if commit:
            db.session.commit()
        return 0

    q_ids = [a.question_id for a in answers]
    existing_rows = {
        r.question_id: r
        for r in db.session.scalars(
            select(MistakeProgress)
            .where(
                MistakeProgress.user_id == attempt.user_id,
                MistakeProgress.question_id.in_(q_ids),
            )
            .order_by(MistakeProgress.question_id.asc())
            .with_for_update()
        ).all()
    }

    prior_wrong_qids = set(
        db.session.scalars(
            select(AttemptAnswer.question_id)
            .join(Attempt, Attempt.id == AttemptAnswer.attempt_id)
            .where(
                Attempt.user_id == attempt.user_id,
                Attempt.status == "completed",
                Attempt.id != attempt.id,
                AttemptAnswer.question_id.in_(q_ids),
                AttemptAnswer.selected_option_id.is_not(None),
                AttemptAnswer.is_correct.is_(False),
            )
            .distinct()
        ).all()
    )

    updated = 0
    for ans in answers:
        qid = ans.question_id
        is_corr = bool(ans.is_correct)
        row = existing_rows.get(qid)
        has_prior_mistake = (row is not None and row.last_wrong_at is not None) or (
            qid in prior_wrong_qids
        )

        if is_corr and not has_prior_mistake and row is None:
            continue

        if row is None:
            row = _upsert_progress_shell(attempt.user_id, qid, now)
            prior_events = [
                ev
                for ev in _fetch_question_history_events(attempt.user_id, qid)
                if ev[1] != attempt.id
            ]
            if prior_events:
                state, ever_wrong = replay_events_to_state(prior_events)
            else:
                state, ever_wrong = ProgressState(), False
            if not is_corr:
                ever_wrong = True
            state = apply_event_to_state(
                state,
                is_correct=is_corr,
                event_time=event_time,
                attempt_id=attempt.id,
                has_prior_mistake=ever_wrong,
            )
            _write_state_to_row(row, state, now)
            updated += 1
        else:
            state = _state_from_row(row)
            if (
                row.last_processed_attempt_id is None
                and row.last_wrong_at is None
                and row.mastered_at is None
                and row.unmastered_at is None
                and has_prior_mistake
            ):
                prior_events = [
                    ev
                    for ev in _fetch_question_history_events(attempt.user_id, qid)
                    if ev[1] != attempt.id
                ]
                state, ever_wrong = replay_events_to_state(prior_events)
            else:
                ever_wrong = has_prior_mistake or (not is_corr)
            state = apply_event_to_state(
                state,
                is_correct=is_corr,
                event_time=event_time,
                attempt_id=attempt.id,
                has_prior_mistake=ever_wrong,
            )
            _write_state_to_row(row, state, now)
            updated += 1

    attempt.progress_processed_at = now
    db.session.flush()
    if commit:
        db.session.commit()
    return updated


def compute_progress_snapshot_from_history(events, row: Optional[MistakeProgress] = None, now: Optional[datetime] = None):
    """Derive display status/streak/next_review_at without mutating the database."""
    ref_now = ensure_utc(now or now_utc())
    if row is not None and (
        row.last_processed_attempt_id is not None
        or row.last_wrong_at is not None
        or row.mastered_at is not None
        or row.unmastered_at is not None
    ):
        state = _state_from_row(row)
    else:
        state, _ = replay_events_to_state(events)

    return {
        "status": state.status,
        "correct_streak": state.correct_streak,
        "last_reviewed_at": state.last_reviewed_at,
        "last_counted_correct_at": state.last_counted_correct_at,
        "last_wrong_at": state.last_wrong_at,
        "next_review_at": state.next_review_at,
        "mastered_at": state.mastered_at,
        "mastery_source": state.mastery_source,
        "is_due": is_due(state.next_review_at, ref_now),
    }


def save_note(user_id: int, question_id: int, raw_note, expected_version: int):
    """Create/update/clear note with strict optimistic locking on note_version.

    - Unsaved note starts at note_version = 0.
    - Every successful save strictly increments note_version by 1 (0 -> 1 -> 2 -> ...).
    - Concurrent saves with the same stale note_version return (row, True) -> HTTP 409.
    - Never modifies progress fields (streak, mastery, schedule).
    """
    if isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version < 0:
        raise ValueError("note_version phải là số nguyên >= 0.")

    if raw_note is None:
        clean_note = None
    else:
        if not isinstance(raw_note, str):
            raise ValueError("Ghi chú phải là chuỗi văn bản.")
        clean_note = raw_note.strip()
        if len(clean_note) > MAX_NOTE_LENGTH:
            raise ValueError(f"Ghi chú tối đa {MAX_NOTE_LENGTH} ký tự.")
        if clean_note == "":
            clean_note = None

    now = now_utc()
    # Upsert row shell safely with note_version=0 so concurrent first saves serialize on FOR UPDATE
    row = _upsert_progress_shell(user_id, question_id, now)
    current_version = int(row.note_version or 0)

    if expected_version != current_version:
        db.session.rollback()
        return row, True

    row.note = clean_note
    row.note_version = current_version + 1
    row.note_updated_at = now
    row.updated_at = now
    db.session.commit()
    return row, False


def set_manual_mastery(user_id: int, question_id: int, mastered: bool):
    """Explicitly mark or unmark a question as mastered.

    - mastered=True: sets mastered_at=now, mastery_source='manual', keeps +30d maintenance schedule.
    - mastered=False: clears mastery, resets streak to 0, sets last_reviewed_at=now (REVIEWING),
      sets unmastered_at=now (blocks stale auto-restore), and makes it due now.
    """
    now = now_utc()
    row = _upsert_progress_shell(user_id, question_id, now)

    if (
        row.last_processed_attempt_id is None
        and row.last_wrong_at is None
        and row.mastered_at is None
        and row.unmastered_at is None
    ):
        events = _fetch_question_history_events(user_id, question_id)
        if events:
            state, _ = replay_events_to_state(events)
            _write_state_to_row(row, state, now)

    if mastered:
        row.mastered_at = now
        row.mastery_source = "manual"
        row.unmastered_at = None
        if row.next_review_at is None or ensure_utc(row.next_review_at) <= now:
            row.next_review_at = compute_next_review_utc(now, 30)
    else:
        row.mastered_at = None
        row.mastery_source = None
        row.correct_streak = 0
        row.last_reviewed_at = now
        row.unmastered_at = now
        row.next_review_at = now

    row.updated_at = now
    row.version = (row.version or 1) + 1
    db.session.commit()
    return row
