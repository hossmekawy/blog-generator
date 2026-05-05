"""
Round-robin key rotation with automatic failure tracking.
Keys that exceed MAX_KEY_FAIL_COUNT are skipped until manually re-enabled.
"""
from datetime import datetime
from flask import current_app


def get_next_key(provider: str):
    """
    Return the ApiKey ORM object with the oldest last_used timestamp
    for the given provider, skipping disabled or failed-out keys.
    Returns None if no usable key exists.
    """
    from models import ApiKey
    from config import Config

    max_fails = Config.MAX_KEY_FAIL_COUNT
    key = (
        ApiKey.query
        .filter_by(provider=provider, is_active=True)
        .filter(ApiKey.fail_count <= max_fails)
        .order_by(ApiKey.last_used.asc().nullsfirst())
        .first()
    )
    return key


def mark_key_used(key_id: int):
    from extensions import db
    from models import ApiKey

    key = ApiKey.query.get(key_id)
    if key:
        key.last_used = datetime.utcnow()
        db.session.commit()


def mark_key_failed(key_id: int):
    from extensions import db
    from models import ApiKey

    key = ApiKey.query.get(key_id)
    if key:
        key.fail_count += 1
        key.last_used = datetime.utcnow()
        if key.fail_count > Config_max_fails():
            current_app.logger.warning(
                f"ApiKey {key_id} ({key.provider}) exceeded fail limit and will be skipped."
            )
        db.session.commit()


def Config_max_fails():
    from config import Config
    return Config.MAX_KEY_FAIL_COUNT


def reset_key_fails(key_id: int):
    from extensions import db
    from models import ApiKey

    key = ApiKey.query.get(key_id)
    if key:
        key.fail_count = 0
        key.is_active = True
        db.session.commit()
