"""
HTTP publishing service with retry + backoff.
Sends the blog post payload to the account's configured endpoint.
"""
import logging
import time
from datetime import datetime

import requests

from extensions import db
from models import BlogPost, Log

logger = logging.getLogger(__name__)


def _add_log(account_id, post_id, action, status, message):
    db.session.add(Log(
        account_id=account_id,
        post_id=post_id,
        action=action,
        status=status,
        message=message[:2000],
    ))
    db.session.commit()


class Publisher:
    def publish(self, post: BlogPost, account) -> bool:
        if not account.api_endpoint:
            _add_log(account.id, post.id, "publish", "error", "No API endpoint configured")
            post.status = "failed"
            post.error_message = "No API endpoint configured"
            db.session.commit()
            return False

        payload = post.to_publish_payload()
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {account.api_token or ''}",
        }

        from config import Config

        retries = Config.PUBLISH_RETRY_COUNT
        delay = Config.PUBLISH_RETRY_DELAY

        for attempt in range(1, retries + 1):
            try:
                resp = requests.post(
                    account.api_endpoint,
                    json=payload,
                    headers=headers,
                    timeout=30,
                )
                if resp.status_code in (200, 201, 202):
                    post.status = "published"
                    post.published_at = datetime.utcnow()
                    db.session.commit()
                    _add_log(
                        account.id, post.id, "publish", "success",
                        f"Published successfully (HTTP {resp.status_code})"
                    )
                    return True
                else:
                    msg = f"Attempt {attempt}/{retries} — HTTP {resp.status_code}: {resp.text[:200]}"
                    logger.warning(msg)
                    _add_log(account.id, post.id, "publish", "warning", msg)
            except requests.RequestException as exc:
                msg = f"Attempt {attempt}/{retries} — Request error: {exc}"
                logger.warning(msg)
                _add_log(account.id, post.id, "publish", "warning", msg)

            if attempt < retries:
                time.sleep(delay * attempt)

        post.status = "failed"
        post.error_message = f"Failed after {retries} attempts"
        db.session.commit()
        _add_log(account.id, post.id, "publish", "error",
                 f"Publishing failed after {retries} attempts")
        return False

    def test_connection(self, endpoint: str, token: str) -> tuple[bool, str]:
        """Fire a lightweight HEAD/GET to verify connectivity."""
        headers = {"Authorization": f"Bearer {token or ''}"}
        try:
            resp = requests.head(endpoint, headers=headers, timeout=10, allow_redirects=True)
            if resp.status_code < 500:
                return True, f"Endpoint reachable (HTTP {resp.status_code})"
            return False, f"Server error: HTTP {resp.status_code}"
        except requests.ConnectionError as exc:
            return False, f"Connection failed: {exc}"
        except requests.Timeout:
            return False, "Connection timed out"
        except Exception as exc:
            return False, str(exc)
