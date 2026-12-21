"""Flask CLI commands for safely backfilling MistakeProgress from legacy history."""
import click
from flask.cli import with_appcontext
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.extensions import db
from app.models import Attempt, AttemptAnswer, MistakeProgress
from app.notebook.constants import ensure_utc, now_utc
from app.notebook.review_service import (
    _write_state_to_row,
    replay_events_to_state,
)


def _row_progress_watermark(row: MistakeProgress):
    """Return (timestamp_utc, attempt_id) representing the latest event already applied."""
    ts = ensure_utc(row.last_reviewed_at or row.last_wrong_at)
    return ts, row.last_processed_attempt_id


def _is_row_newer_or_equal(row: MistakeProgress, latest_ev_time, latest_attempt_id) -> bool:
    """True if row already reflects progress at or after (latest_ev_time, latest_attempt_id)."""
    row_ts, row_att_id = _row_progress_watermark(row)
    if row_ts is None:
        return False
    if row_ts > latest_ev_time:
        return True
    if row_ts == latest_ev_time:
        if row_att_id is None:
            return False
        if latest_attempt_id is not None and row_att_id >= latest_attempt_id:
            return True
    return False


def _needs_backfill(row, latest_ev_time, latest_attempt_id) -> bool:
    """Only replay missing or older progress without a manual override."""
    return row is None or (
        row.mastery_source != "manual"
        and row.unmastered_at is None
        and not _is_row_newer_or_equal(row, latest_ev_time, latest_attempt_id)
    )


def backfill_mistake_progress(*, dry_run=True, batch_size=100):
    """Idempotently backfill mistake_progress for all (user_id, question_id) with mistakes.

    - Reads completed, answered events ordered by (coalesce(submit_time, start_time), attempt_id).
    - Uses the exact same replay_events_to_state rules as online processing.
    - Uses per-pair row-level locking (FOR UPDATE) to avoid long transactions and deadlocks.
    - Never overwrites notes, manual mastery/unmaster actions, or newer online progress.
    - dry_run=True performs zero writes.
    """
    pairs = db.session.execute(
        select(Attempt.user_id, AttemptAnswer.question_id)
        .join(AttemptAnswer, AttemptAnswer.attempt_id == Attempt.id)
        .where(
            Attempt.status == "completed",
            AttemptAnswer.selected_option_id.is_not(None),
            AttemptAnswer.is_correct.is_(False),
        )
        .group_by(Attempt.user_id, AttemptAnswer.question_id)
        .order_by(Attempt.user_id.asc(), AttemptAnswer.question_id.asc())
    ).all()

    total_pairs = len(pairs)
    created_or_updated = 0
    skipped = 0
    now = now_utc()

    for user_id, question_id in pairs:
        ev_time = func.coalesce(Attempt.submit_time, Attempt.start_time)
        rows = db.session.execute(
            select(ev_time.label("ev_time"), Attempt.id, AttemptAnswer.is_correct)
            .join(Attempt, Attempt.id == AttemptAnswer.attempt_id)
            .where(
                Attempt.user_id == user_id,
                Attempt.status == "completed",
                AttemptAnswer.question_id == question_id,
                AttemptAnswer.selected_option_id.is_not(None),
                AttemptAnswer.is_correct.is_not(None),
            )
            .order_by(ev_time.asc(), Attempt.id.asc(), AttemptAnswer.id.asc())
        ).all()
        events = [(ensure_utc(r.ev_time), r.id, bool(r.is_correct)) for r in rows]
        if not events:
            skipped += 1
            continue

        latest_ev_time, latest_attempt_id, _ = events[-1]
        state, ever_wrong = replay_events_to_state(events)
        if not ever_wrong:
            skipped += 1
            continue

        if dry_run:
            existing = db.session.get(MistakeProgress, (user_id, question_id))
            if _needs_backfill(existing, latest_ev_time, latest_attempt_id):
                created_or_updated += 1
            else:
                skipped += 1
            continue

        # Short per-pair atomic transaction with row lock (sorted order avoids deadlocks)
        db.session.execute(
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
        locked = db.session.scalar(
            select(MistakeProgress)
            .where(
                MistakeProgress.user_id == user_id,
                MistakeProgress.question_id == question_id,
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        # Re-evaluate against the row returned after waiting for concurrent writers.
        if locked is None or not _needs_backfill(locked, latest_ev_time, latest_attempt_id):
            db.session.rollback()
            skipped += 1
            continue

        # Preserve note / note_version / note_updated_at untouched
        _write_state_to_row(locked, state, now)
        db.session.commit()
        created_or_updated += 1

    return {
        "dry_run": bool(dry_run),
        "total_pairs": total_pairs,
        "would_update" if dry_run else "updated": created_or_updated,
        "skipped": skipped,
    }


@click.command("backfill-mistakes")
@click.option("--dry-run/--apply", default=True, help="Chỉ mô phỏng (mặc định) hoặc ghi thật vào DB.")
@click.option("--batch-size", default=100, type=int, help="Số cặp (user, question) xử lý mỗi đợt.")
@with_appcontext
def backfill_mistakes_command(dry_run, batch_size):
    """Khởi tạo bảng mistake_progress từ lịch sử bài làm cũ (an toàn, chạy lại được)."""
    result = backfill_mistake_progress(dry_run=dry_run, batch_size=batch_size)
    mode = "DRY-RUN (không ghi DB)" if result["dry_run"] else "ĐÃ ÁP DỤNG"
    key = "would_update" if result["dry_run"] else "updated"
    click.echo(
        f"[backfill-mistakes] {mode} | total={result['total_pairs']} | "
        f"{key}={result[key]} | skipped={result['skipped']}"
    )
