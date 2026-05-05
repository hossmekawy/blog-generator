"""
APScheduler wrapper.

Each account's schedule is stored in DB as JSON and rebuilt on every app start.
Job IDs: 'account_<id>'  (one job per account — APScheduler handles multi-time cron natively).
"""
import logging

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.jobstores.sqlalchemy import SQLAlchemyJobStore

logger = logging.getLogger(__name__)

_scheduler: BackgroundScheduler | None = None


def init_scheduler(app):
    global _scheduler

    _scheduler = BackgroundScheduler(
        jobstores={"default": SQLAlchemyJobStore(url=app.config["SQLALCHEMY_DATABASE_URI"])},
        job_defaults={"coalesce": True, "max_instances": 1, "misfire_grace_time": 600},
        timezone="UTC",
    )
    _scheduler.start()
    logger.info("APScheduler started.")

    with app.app_context():
        from models import Account
        for account in Account.query.filter_by(active=True).all():
            try:
                schedule_account(account)
            except Exception as exc:
                logger.warning(f"Could not schedule account {account.id}: {exc}")


# ── Public helpers ─────────────────────────────────────────────────────────────

def schedule_account(account):
    if _scheduler is None:
        return

    job_id = _job_id(account.id)
    _remove_job(job_id)

    if not account.active:
        return

    trigger = _make_trigger(account.schedule_dict)
    if trigger is None:
        return

    _scheduler.add_job(
        func=_run_job,
        trigger=trigger,
        id=job_id,
        args=[account.id],
        replace_existing=True,
    )
    logger.info(f"Scheduled account {account.id} ({account.name}) → {account.schedule_dict}")


def remove_account_job(account_id: int):
    _remove_job(_job_id(account_id))


def get_next_run_time(account_id: int) -> str | None:
    if _scheduler is None:
        return None
    try:
        job = _scheduler.get_job(_job_id(account_id))
        if job and job.next_run_time:
            return job.next_run_time.strftime("%Y-%m-%d %H:%M UTC")
    except Exception:
        pass
    return None


# ── Trigger factory ────────────────────────────────────────────────────────────

_SIMPLE_INTERVALS = {
    "every_15m":  dict(minutes=15),
    "every_30m":  dict(minutes=30),
    "every_1h":   dict(hours=1),
    "every_2h":   dict(hours=2),
    "every_3h":   dict(hours=3),
    "every_4h":   dict(hours=4),
    "every_6h":   dict(hours=6),
    "every_8h":   dict(hours=8),
    "every_12h":  dict(hours=12),
}


def _make_trigger(config: dict):
    t = config.get("type", "disabled")

    # ── simple named intervals ────────────────────────────────────
    if t in _SIMPLE_INTERVALS:
        return IntervalTrigger(**_SIMPLE_INTERVALS[t])

    # ── custom interval (value + unit) ────────────────────────────
    if t == "interval":
        val  = int(config.get("value", 1))
        unit = config.get("unit", "hours")
        if unit == "minutes":
            return IntervalTrigger(minutes=max(1, val))
        return IntervalTrigger(hours=max(1, val))

    # ── daily at one or more specific times ───────────────────────
    if t == "daily":
        times = config.get("times", ["08:00"])
        if not times:
            times = ["08:00"]
        hours   = ",".join(str(int(t.split(":")[0])) for t in times)
        minutes = ",".join(str(int(t.split(":")[1])) for t in times)
        return CronTrigger(hour=hours, minute=minutes)

    # ── weekdays only (Mon–Fri) ────────────────────────────────────
    if t == "weekdays":
        time_str = config.get("time", "08:00")
        h, m = _parse_time(time_str)
        return CronTrigger(day_of_week="mon-fri", hour=h, minute=m)

    # ── weekends only (Sat–Sun) ────────────────────────────────────
    if t == "weekends":
        time_str = config.get("time", "09:00")
        h, m = _parse_time(time_str)
        return CronTrigger(day_of_week="sat,sun", hour=h, minute=m)

    # ── pick days of week ─────────────────────────────────────────
    if t == "weekly":
        days     = config.get("days", ["sun"])
        time_str = config.get("time", "08:00")
        h, m     = _parse_time(time_str)
        day_str  = ",".join(days) if days else "sun"
        return CronTrigger(day_of_week=day_str, hour=h, minute=m)

    # ── monthly ───────────────────────────────────────────────────
    if t == "monthly":
        day      = int(config.get("day", 1))
        time_str = config.get("time", "08:00")
        h, m     = _parse_time(time_str)
        return CronTrigger(day=day, hour=h, minute=m)

    # ── raw cron expression ───────────────────────────────────────
    if t == "custom":
        cron = config.get("cron", "0 8 * * *").strip()
        try:
            parts = cron.split()
            if len(parts) == 5:
                mn, hr, dy, mo, dow = parts
                return CronTrigger(minute=mn, hour=hr, day=dy, month=mo, day_of_week=dow)
        except Exception as exc:
            logger.warning(f"Invalid cron expression '{cron}': {exc}")

    return None  # disabled or unrecognized


# ── Internals ─────────────────────────────────────────────────────────────────

def _job_id(account_id: int) -> str:
    return f"account_{account_id}"


def _remove_job(job_id: str):
    if _scheduler is None:
        return
    try:
        _scheduler.remove_job(job_id)
    except Exception:
        pass


def _parse_time(time_str: str) -> tuple[int, int]:
    try:
        h, m = time_str.split(":")
        return int(h), int(m)
    except Exception:
        return 8, 0


def _run_job(account_id: int):
    from app import create_app
    app = create_app()
    with app.app_context():
        try:
            from services.blog_generator import generate_and_publish
            generate_and_publish(account_id)
        except Exception as exc:
            logger.error(f"Scheduled job account {account_id} failed: {exc}", exc_info=True)
